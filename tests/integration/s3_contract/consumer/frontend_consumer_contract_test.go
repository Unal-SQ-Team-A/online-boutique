package consumer_test

import (
	"context"
	"encoding/json"
	"net"
	"os"
	"path/filepath"
	"testing"
	"time"

	pb "github.com/GoogleCloudPlatform/microservices-demo/src/frontend/genproto"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"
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

func loadContract(t *testing.T) recommendationContract {
	t.Helper()
	raw, err := os.ReadFile(filepath.Join("..", "contract_recommendation.json"))
	if err != nil {
		t.Fatalf("failed to read contract_recommendation.json: %v", err)
	}
	var c recommendationContract
	if err := json.Unmarshal(raw, &c); err != nil {
		t.Fatalf("failed to parse contract_recommendation.json: %v", err)
	}
	return c
}

type contractProviderMock struct {
	pb.UnimplementedRecommendationServiceServer
	pb.UnimplementedProductCatalogServiceServer
	catalog           []string
	maxItems          int
	injectEmpty       bool
	injectDrift       bool
}

func (m *contractProviderMock) ListRecommendations(_ context.Context, req *pb.ListRecommendationsRequest) (*pb.ListRecommendationsResponse, error) {
	if m.injectEmpty {
		return &pb.ListRecommendationsResponse{ProductIds: []string{}}, nil
	}
	if m.injectDrift {
		// Defecto 1 (Interface Drift): provider returns malformed/unrecognized IDs or breaks contract schema
		return &pb.ListRecommendationsResponse{ProductIds: []string{"DRIFT-UNKNOWN-999", ""}}, nil
	}

	excluded := make(map[string]bool, len(req.GetProductIds()))
	for _, id := range req.GetProductIds() {
		excluded[id] = true
	}

	var out []string
	for _, id := range m.catalog {
		if !excluded[id] {
			out = append(out, id)
			if len(out) >= m.maxItems {
				break
			}
		}
	}
	return &pb.ListRecommendationsResponse{ProductIds: out}, nil
}

func (m *contractProviderMock) GetProduct(_ context.Context, req *pb.GetProductRequest) (*pb.Product, error) {
	for _, id := range m.catalog {
		if id == req.GetId() {
			return &pb.Product{Id: id, Name: "Product " + id}, nil
		}
	}
	return nil, status.Errorf(codes.NotFound, "product %q not in catalog", req.GetId())
}

func startContractMockServer(t *testing.T, srvImpl *contractProviderMock) (pb.RecommendationServiceClient, pb.ProductCatalogServiceClient) {
	t.Helper()
	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to bind ephemeral TCP port: %v", err)
	}
	srv := grpc.NewServer()
	pb.RegisterRecommendationServiceServer(srv, srvImpl)
	pb.RegisterProductCatalogServiceServer(srv, srvImpl)
	go func() { _ = srv.Serve(lis) }()

	conn, err := grpc.NewClient(lis.Addr().String(), grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatalf("failed to dial contract server: %v", err)
	}
	t.Cleanup(func() {
		_ = conn.Close()
		srv.Stop()
		_ = lis.Close()
	})
	return pb.NewRecommendationServiceClient(conn), pb.NewProductCatalogServiceClient(conn)
}

// consumeRecommendations mirrors frontend/rpc.go:getRecommendations with contract assertions.
func consumeRecommendations(
	ctx context.Context,
	recClient pb.RecommendationServiceClient,
	catClient pb.ProductCatalogServiceClient,
	userID string,
	cartIDs []string,
	maxProvider int,
	maxDisplay int,
) ([]*pb.Product, error) {
	resp, err := recClient.ListRecommendations(ctx, &pb.ListRecommendationsRequest{
		UserId:     userID,
		ProductIds: cartIDs,
	})
	if err != nil {
		return nil, err
	}
	if len(resp.GetProductIds()) > maxProvider {
		return nil, status.Errorf(codes.InvalidArgument, "data boundary violated: received %d > max %d", len(resp.GetProductIds()), maxProvider)
	}

	out := make([]*pb.Product, 0, len(resp.GetProductIds()))
	for _, id := range resp.GetProductIds() {
		if id == "" {
			return nil, status.Error(codes.InvalidArgument, "interface drift: empty product_id in recommendation response")
		}
		p, err := catClient.GetProduct(ctx, &pb.GetProductRequest{Id: id})
		if err != nil {
			return nil, err
		}
		out = append(out, p)
	}
	if len(out) > maxDisplay {
		out = out[:maxDisplay]
	}
	return out, nil
}

// [TC-INT-06] Consumer side (frontend): processes <= 5 provider IDs, hydrates, and caps at 4.
func TestTC_INT_06_FrontendConsumerHonorsRecommendationContract(t *testing.T) {
	contract := loadContract(t)
	interaction := contract.Interactions[0]

	recClient, catClient := startContractMockServer(t, &contractProviderMock{
		catalog:  interaction.CatalogProductIDs,
		maxItems: contract.Invariants.MaxProviderRecommendations,
	})

	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	products, err := consumeRecommendations(
		ctx,
		recClient,
		catClient,
		interaction.Request.UserID,
		interaction.Request.ProductIDs,
		contract.Invariants.MaxProviderRecommendations,
		contract.Invariants.MaxConsumerDisplay,
	)
	if err != nil {
		t.Fatalf("[TC-INT-06] consumer contract failed: %v", err)
	}
	if len(products) != contract.Invariants.MaxConsumerDisplay {
		t.Fatalf("[TC-INT-06] expected consumer to cap recommendations at %d, got %d",
			contract.Invariants.MaxConsumerDisplay, len(products))
	}
	for _, p := range products {
		if p.GetId() == interaction.Request.ProductIDs[0] {
			t.Fatalf("[TC-INT-06] cart item %q leaked into recommendations", p.GetId())
		}
	}
}

// [TC-INT-07] Consumer side (frontend): tolerates empty product_ids response gracefully.
func TestTC_INT_07_FrontendConsumerToleratesEmptyRecommendations(t *testing.T) {
	contract := loadContract(t)
	interaction := contract.Interactions[1]

	recClient, catClient := startContractMockServer(t, &contractProviderMock{
		catalog:     interaction.CatalogProductIDs,
		maxItems:    contract.Invariants.MaxProviderRecommendations,
		injectEmpty: true,
	})

	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	products, err := consumeRecommendations(
		ctx,
		recClient,
		catClient,
		interaction.Request.UserID,
		interaction.Request.ProductIDs,
		contract.Invariants.MaxProviderRecommendations,
		contract.Invariants.MaxConsumerDisplay,
	)
	if err != nil {
		t.Fatalf("[TC-INT-07] consumer failed on empty recommendation response: %v", err)
	}
	if len(products) != 0 {
		t.Fatalf("[TC-INT-07] expected 0 products on empty response, got %d", len(products))
	}
}

// [EXP-MUT-01] Controlled Mutation Experiment 1 (Interface Drift):
// When MUTATE_INTERFACE_DRIFT=1, provider returns drifted/invalid product_ids payload.
func TestEXP_MUT_01_InterfaceDriftExperiment(t *testing.T) {
	contract := loadContract(t)
	interaction := contract.Interactions[0]
	drift := os.Getenv("MUTATE_INTERFACE_DRIFT") == "1"

	recClient, catClient := startContractMockServer(t, &contractProviderMock{
		catalog:     interaction.CatalogProductIDs,
		maxItems:    contract.Invariants.MaxProviderRecommendations,
		injectDrift: drift,
	})

	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	_, err := consumeRecommendations(
		ctx,
		recClient,
		catClient,
		interaction.Request.UserID,
		interaction.Request.ProductIDs,
		contract.Invariants.MaxProviderRecommendations,
		contract.Invariants.MaxConsumerDisplay,
	)
	if err != nil {
		t.Fatalf("[EXP-MUT-01] Interface drift detected: %v", err)
	}
}

// [EXP-MUT-02] Controlled Mutation Experiment 2 (Data Boundary):
// When MUTATE_DATA_BOUNDARY=1, consumer narrows its max allowed items to 3 while provider sends 5.
func TestEXP_MUT_02_DataBoundaryExperiment(t *testing.T) {
	contract := loadContract(t)
	interaction := contract.Interactions[0]

	recClient, catClient := startContractMockServer(t, &contractProviderMock{
		catalog:  interaction.CatalogProductIDs,
		maxItems: contract.Invariants.MaxProviderRecommendations,
	})

	maxAllowed := contract.Invariants.MaxProviderRecommendations
	if os.Getenv("MUTATE_DATA_BOUNDARY") == "1" {
		maxAllowed = 3 // Consumer narrows boundary from 5 to 3
	}

	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	_, err := consumeRecommendations(
		ctx,
		recClient,
		catClient,
		interaction.Request.UserID,
		interaction.Request.ProductIDs,
		maxAllowed,
		contract.Invariants.MaxConsumerDisplay,
	)
	if err != nil {
		t.Fatalf("[EXP-MUT-02] Data boundary mismatch detected: %v", err)
	}
}
