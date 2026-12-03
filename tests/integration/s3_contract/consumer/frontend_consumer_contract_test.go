package consumer_test

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"runtime"
	"strings"
	"testing"
	"time"

	pb "github.com/GoogleCloudPlatform/microservices-demo/src/frontend/genproto"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
)

var (
	frontendBinaryPath string
	frontendSrcDir     string
)

type recommendationContract struct {
	Invariants struct {
		MaxProviderRecommendations int  `json:"max_provider_recommendations"`
		MaxConsumerDisplay         int  `json:"max_consumer_display"`
		ExcludeInputIDs            bool `json:"exclude_input_ids"`
		TolerateEmptyResponse      bool `json:"tolerate_empty_response"`
		NoDuplicates               bool `json:"no_duplicates"`
	} `json:"invariants"`
	Interactions []struct {
		ID                string   `json:"id"`
		CatalogProductIDs []string `json:"catalog_product_ids"`
		Request           struct {
			UserID     string   `json:"user_id"`
			ProductIDs []string `json:"product_ids"`
		} `json:"request"`
	} `json:"interactions"`
}

func TestMain(m *testing.M) {
	tmpDir, err := os.MkdirTemp("", "s3-frontend-bin-*")
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to create temp dir: %v\n", err)
		os.Exit(1)
	}

	binaryName := "frontend"
	if runtime.GOOS == "windows" {
		binaryName += ".exe"
	}
	frontendBinaryPath = filepath.Join(tmpDir, binaryName)

	frontendSrcDir, err = filepath.Abs(filepath.Join("..", "..", "..", "..", "src", "frontend"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to resolve frontend dir: %v\n", err)
		_ = os.RemoveAll(tmpDir)
		os.Exit(1)
	}

	build := exec.Command("go", "build", "-o", frontendBinaryPath, ".")
	build.Dir = frontendSrcDir
	if output, err := build.CombinedOutput(); err != nil {
		fmt.Fprintf(os.Stderr, "failed to build real frontend: %v\n%s\n", err, output)
		_ = os.RemoveAll(tmpDir)
		os.Exit(1)
	}

	code := m.Run()
	if err := os.RemoveAll(tmpDir); err != nil {
		fmt.Fprintf(os.Stderr, "failed to remove temporary frontend binary: %v\n", err)
		if code == 0 {
			code = 1
		}
	}
	os.Exit(code)
}

func loadContract(t *testing.T) recommendationContract {
	t.Helper()
	raw, err := os.ReadFile(filepath.Join("..", "contract_recommendation.json"))
	if err != nil {
		t.Fatalf("failed to read contract_recommendation.json: %v", err)
	}
	var contract recommendationContract
	if err := json.Unmarshal(raw, &contract); err != nil {
		t.Fatalf("failed to parse contract_recommendation.json: %v", err)
	}
	return contract
}

type frontendBackend struct {
	pb.UnimplementedRecommendationServiceServer
	pb.UnimplementedProductCatalogServiceServer
	pb.UnimplementedCurrencyServiceServer
	pb.UnimplementedCartServiceServer
	pb.UnimplementedAdServiceServer

	recommendationIDs []string
	requests          chan *pb.ListRecommendationsRequest
}

func (s *frontendBackend) ListRecommendations(_ context.Context, req *pb.ListRecommendationsRequest) (*pb.ListRecommendationsResponse, error) {
	request := &pb.ListRecommendationsRequest{
		UserId:     req.GetUserId(),
		ProductIds: append([]string(nil), req.GetProductIds()...),
	}
	select {
	case s.requests <- request:
	default:
	}
	return &pb.ListRecommendationsResponse{ProductIds: append([]string(nil), s.recommendationIDs...)}, nil
}

func (s *frontendBackend) GetProduct(_ context.Context, req *pb.GetProductRequest) (*pb.Product, error) {
	if req.GetId() == "DRIFT-UNKNOWN-999" {
		return nil, status.Errorf(codes.NotFound, "product %q not in catalog", req.GetId())
	}
	name := "Recommended " + req.GetId()
	if req.GetId() == "OLJCESPC7Z" {
		name = "Current product"
	}
	return &pb.Product{
		Id:          req.GetId(),
		Name:        name,
		Description: "Contract test product",
		PriceUsd:    &pb.Money{CurrencyCode: "USD", Units: 19, Nanos: 990000000},
	}, nil
}

func (s *frontendBackend) GetSupportedCurrencies(context.Context, *pb.Empty) (*pb.GetSupportedCurrenciesResponse, error) {
	return &pb.GetSupportedCurrenciesResponse{CurrencyCodes: []string{"USD"}}, nil
}

func (s *frontendBackend) Convert(_ context.Context, req *pb.CurrencyConversionRequest) (*pb.Money, error) {
	return req.GetFrom(), nil
}

func (s *frontendBackend) GetCart(_ context.Context, req *pb.GetCartRequest) (*pb.Cart, error) {
	return &pb.Cart{UserId: req.GetUserId()}, nil
}

func (s *frontendBackend) GetAds(context.Context, *pb.AdRequest) (*pb.AdResponse, error) {
	return nil, status.Error(codes.Unavailable, "ads are outside this contract test")
}

type frontendStack struct {
	baseURL    string
	backend    *frontendBackend
	httpClient *http.Client
}

func startFrontend(t *testing.T, recommendationIDs []string) *frontendStack {
	t.Helper()

	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to listen for ephemeral frontend dependencies: %v", err)
	}
	backend := &frontendBackend{
		recommendationIDs: append([]string(nil), recommendationIDs...),
		requests:          make(chan *pb.ListRecommendationsRequest, 1),
	}
	grpcServer := grpc.NewServer()
	pb.RegisterRecommendationServiceServer(grpcServer, backend)
	pb.RegisterProductCatalogServiceServer(grpcServer, backend)
	pb.RegisterCurrencyServiceServer(grpcServer, backend)
	pb.RegisterCartServiceServer(grpcServer, backend)
	pb.RegisterAdServiceServer(grpcServer, backend)
	go func() { _ = grpcServer.Serve(listener) }()
	t.Cleanup(func() {
		grpcServer.Stop()
		_ = listener.Close()
	})

	httpPort := allocatePort(t)
	baseURL := fmt.Sprintf("http://127.0.0.1:%d", httpPort)
	grpcAddr := listener.Addr().String()
	cmd := exec.Command(frontendBinaryPath)
	cmd.Dir = frontendSrcDir
	cmd.Stdout = os.Stderr
	cmd.Stderr = os.Stderr
	cmd.Env = append(os.Environ(),
		"LISTEN_ADDR=127.0.0.1",
		fmt.Sprintf("PORT=%d", httpPort),
		"ENABLE_PROFILER=0",
		"ENABLE_TRACING=0",
		"PRODUCT_CATALOG_SERVICE_ADDR="+grpcAddr,
		"CURRENCY_SERVICE_ADDR="+grpcAddr,
		"CART_SERVICE_ADDR="+grpcAddr,
		"RECOMMENDATION_SERVICE_ADDR="+grpcAddr,
		"CHECKOUT_SERVICE_ADDR="+grpcAddr,
		"SHIPPING_SERVICE_ADDR="+grpcAddr,
		"AD_SERVICE_ADDR="+grpcAddr,
		"SHOPPING_ASSISTANT_SERVICE_ADDR="+grpcAddr,
	)
	if err := cmd.Start(); err != nil {
		t.Fatalf("failed to start real frontend process: %v", err)
	}
	t.Cleanup(func() {
		if cmd.ProcessState == nil {
			_ = cmd.Process.Kill()
			_ = cmd.Wait()
		}
	})

	httpClient := &http.Client{Timeout: 10 * time.Second}
	healthDeadline := time.Now().Add(15 * time.Second)
	for time.Now().Before(healthDeadline) {
		resp, err := httpClient.Get(baseURL + "/_healthz")
		if err == nil {
			_ = resp.Body.Close()
			if resp.StatusCode == http.StatusOK {
				return &frontendStack{baseURL: baseURL, backend: backend, httpClient: httpClient}
			}
		}
		time.Sleep(100 * time.Millisecond)
	}
	t.Fatalf("frontend did not become healthy at %s/_healthz", baseURL)
	return nil
}

func allocatePort(t *testing.T) int {
	t.Helper()
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to allocate ephemeral port: %v", err)
	}
	defer listener.Close()
	return listener.Addr().(*net.TCPAddr).Port
}

func (s *frontendStack) getProductPage(t *testing.T, productID, userID string) (int, string) {
	t.Helper()
	req, err := http.NewRequest(http.MethodGet, s.baseURL+"/product/"+productID, nil)
	if err != nil {
		t.Fatalf("failed to build product page request: %v", err)
	}
	req.AddCookie(&http.Cookie{Name: "shop_session-id", Value: userID})

	resp, err := s.httpClient.Do(req)
	if err != nil {
		t.Fatalf("failed to request frontend product page: %v", err)
	}
	defer resp.Body.Close()
	body, err := io.ReadAll(resp.Body)
	if err != nil {
		t.Fatalf("failed to read product page response: %v", err)
	}
	return resp.StatusCode, string(body)
}

func assertProductRecommendations(t *testing.T, body string, expectedIDs []string) {
	t.Helper()
	if got := strings.Count(body, "Recommended "); got != len(expectedIDs) {
		t.Fatalf("expected %d rendered recommendations, got %d", len(expectedIDs), got)
	}
	for _, id := range expectedIDs {
		if got := strings.Count(body, "Recommended "+id); got != 1 {
			t.Fatalf("expected recommendation %q exactly once in rendered page, got %d", id, got)
		}
	}
}

func waitForRecommendationRequest(t *testing.T, backend *frontendBackend) *pb.ListRecommendationsRequest {
	t.Helper()
	select {
	case req := <-backend.requests:
		return req
	case <-time.After(3 * time.Second):
		t.Fatal("frontend did not call the RecommendationService")
		return nil
	}
}

func validProviderIDs(contract recommendationContract, interaction int) []string {
	inputIDs := make(map[string]bool)
	for _, id := range contract.Interactions[interaction].Request.ProductIDs {
		inputIDs[id] = true
	}
	var ids []string
	for _, id := range contract.Interactions[interaction].CatalogProductIDs {
		if !inputIDs[id] {
			ids = append(ids, id)
			if len(ids) == contract.Invariants.MaxProviderRecommendations {
				break
			}
		}
	}
	return ids
}

func runConsumerContractCase(t *testing.T, contract recommendationContract, interactionIndex int) ([]string, string, *frontendBackend) {
	t.Helper()
	interaction := contract.Interactions[interactionIndex]
	ids := validProviderIDs(contract, interactionIndex)
	if os.Getenv("MUTATE_INTERFACE_DRIFT") == "1" && interactionIndex == 0 {
		ids = append(ids, "DRIFT-UNKNOWN-999")
	}
	if os.Getenv("MUTATE_DUPLICATE_RECOMMENDATION") == "1" && interactionIndex == 0 && len(ids) >= 2 {
		ids[1] = ids[0]
	}

	stack := startFrontend(t, ids)
	statusCode, body := stack.getProductPage(
		t,
		interaction.Request.ProductIDs[0],
		interaction.Request.UserID,
	)
	if statusCode != http.StatusOK {
		t.Fatalf("expected HTTP 200 from frontend product page, got %d: %s", statusCode, body)
	}

	request := waitForRecommendationRequest(t, stack.backend)
	expectedProductIDs := interaction.Request.ProductIDs
	if interactionIndex == 1 {
		expectedProductIDs = []string{interaction.Request.ProductIDs[0]}
	}
	if request.GetUserId() != interaction.Request.UserID ||
		!reflect.DeepEqual(request.GetProductIds(), expectedProductIDs) {
		t.Fatalf("frontend sent unexpected RecommendationService request: %+v", request)
	}
	return ids, body, stack.backend
}

// [TC-INT-06] The real frontend consumes five IDs, hydrates them, and renders at most four.
func TestTC_INT_06_FrontendConsumerHonorsRecommendationContract(t *testing.T) {
	contract := loadContract(t)
	ids, body, _ := runConsumerContractCase(t, contract, 0)
	expected := ids[:contract.Invariants.MaxConsumerDisplay]
	assertProductRecommendations(t, body, expected)
}

// [TC-INT-07] The real frontend renders the product page when the provider returns no IDs.
func TestTC_INT_07_FrontendConsumerToleratesEmptyRecommendations(t *testing.T) {
	contract := loadContract(t)
	_, body, _ := runConsumerContractCase(t, contract, 1)
	assertProductRecommendations(t, body, nil)
}

// [EXP-MUT-01] An unknown provider ID must be detected by the consumer integration assertion.
func TestEXP_MUT_01_InterfaceDriftExperiment(t *testing.T) {
	contract := loadContract(t)
	ids, body, _ := runConsumerContractCase(t, contract, 0)
	assertProductRecommendations(t, body, ids[:contract.Invariants.MaxConsumerDisplay])
}

// [EXP-MUT-02] A duplicated provider ID must be detected in the real frontend response.
func TestEXP_MUT_02_DuplicateDataExperiment(t *testing.T) {
	contract := loadContract(t)
	ids, body, _ := runConsumerContractCase(t, contract, 0)
	assertProductRecommendations(t, body, ids[:contract.Invariants.MaxConsumerDisplay])
}
