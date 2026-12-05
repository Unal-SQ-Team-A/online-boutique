package s4_flow_test

import (
	"bufio"
	"context"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/cookiejar"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"testing"
	"time"

	pb "github.com/GoogleCloudPlatform/microservices-demo/src/frontend/genproto"
	"github.com/redis/go-redis/v9"
	"github.com/testcontainers/testcontainers-go"
	tcredis "github.com/testcontainers/testcontainers-go/modules/redis"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/proto"
)

var (
	frontendBinPath string
	frontendSrcDir  string
	cartProjPath    string
)

func TestMain(m *testing.M) {
	tmpDir, err := os.MkdirTemp("", "s4-flow-bin-*")
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to create temp dir: %v\n", err)
		os.Exit(1)
	}
	defer os.RemoveAll(tmpDir)

	binName := "frontend"
	if runtime.GOOS == "windows" {
		binName += ".exe"
	}
	frontendBinPath = filepath.Join(tmpDir, binName)

	frontendSrcDir, err = filepath.Abs(filepath.Join("..", "..", "..", "src", "frontend"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to resolve frontend dir: %v\n", err)
		os.Exit(1)
	}
	cartProjPath, err = filepath.Abs(filepath.Join("..", "..", "..", "src", "cartservice", "src", "cartservice.csproj"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to resolve cartservice csproj: %v\n", err)
		os.Exit(1)
	}

	buildFrontend := exec.Command("go", "build", "-o", frontendBinPath, ".")
	buildFrontend.Dir = frontendSrcDir
	if out, err := buildFrontend.CombinedOutput(); err != nil {
		fmt.Fprintf(os.Stderr, "failed to build frontend: %v\n%s\n", err, string(out))
		os.Exit(1)
	}

	buildCart := exec.Command("dotnet", "build", cartProjPath, "-c", "Release")
	if out, err := buildCart.CombinedOutput(); err != nil {
		fmt.Fprintf(os.Stderr, "failed to build cartservice: %v\n%s\n", err, string(out))
		os.Exit(1)
	}

	os.Exit(m.Run())
}

type stubCatalogServer struct {
	pb.UnimplementedProductCatalogServiceServer
}

func (s *stubCatalogServer) GetProduct(_ context.Context, req *pb.GetProductRequest) (*pb.Product, error) {
	if req.GetId() == "OLJCESPC7Z" {
		return &pb.Product{
			Id:          "OLJCESPC7Z",
			Name:        "Sunglasses",
			Description: "Add a modern touch to your outfits with these sleek sunglasses.",
			PriceUsd:    &pb.Money{CurrencyCode: "USD", Units: 19, Nanos: 990000000},
		}, nil
	}
	return nil, status.Errorf(codes.NotFound, "product %q not found", req.GetId())
}

func allocateEphemeralPort(t *testing.T) int {
	t.Helper()
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to allocate ephemeral port: %v", err)
	}
	defer l.Close()
	return l.Addr().(*net.TCPAddr).Port
}

type ephemeralStack struct {
	redisContainer *tcredis.RedisContainer
	redisEndpoint  string
	frontendURL    string
}

func bootEphemeralStack(t *testing.T) *ephemeralStack {
	t.Helper()
	ctx := context.Background()

	// 1. Ephemeral Redis via testcontainers-go
	redisC, err := tcredis.Run(ctx, "redis:alpine")
	if err != nil {
		t.Fatalf("failed to start redis:alpine container: %v", err)
	}
	t.Cleanup(func() {
		_ = testcontainers.TerminateContainer(redisC)
	})

	redisEndpoint, err := redisC.Endpoint(ctx, "")
	if err != nil {
		t.Fatalf("failed to get redis endpoint: %v", err)
	}

	// 2. Ephemeral ProductCatalogService gRPC listener on 127.0.0.1:0
	catLis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to listen for catalog stub: %v", err)
	}
	catSrv := grpc.NewServer()
	pb.RegisterProductCatalogServiceServer(catSrv, &stubCatalogServer{})
	go func() { _ = catSrv.Serve(catLis) }()
	t.Cleanup(func() {
		catSrv.Stop()
		_ = catLis.Close()
	})

	// 3. Real cartservice (.NET) on ephemeral Kestrel port connected to Testcontainer Redis
	// Run the built dll directly: `dotnet run` spawns a child process that survives Process.Kill()
	// and keeps the test's stdout/stderr open ("Test I/O incomplete").
	cartDir := filepath.Dir(cartProjPath)
	cartDll := filepath.Join(cartDir, "bin", "Release", "net10.0", "cartservice.dll")
	cartCmd := exec.Command("dotnet", cartDll)
	cartCmd.Dir = cartDir
	cartCmd.Env = append(os.Environ(),
		"ASPNETCORE_URLS=http://127.0.0.1:0",
		"REDIS_ADDR="+redisEndpoint,
	)
	cartStdout, err := cartCmd.StdoutPipe()
	if err != nil {
		t.Fatalf("failed to get cartservice stdout pipe: %v", err)
	}
	cartCmd.Stderr = os.Stderr
	if err := cartCmd.Start(); err != nil {
		t.Fatalf("failed to start cartservice: %v", err)
	}
	t.Cleanup(func() {
		if cartCmd.Process != nil {
			_ = cartCmd.Process.Kill()
			_ = cartCmd.Wait()
		}
	})

	portRegex := regexp.MustCompile(`Now listening on:\s+http://127\.0\.0\.1:(\d+)`)
	cartPortCh := make(chan string, 1)
	go func() {
		scanner := bufio.NewScanner(cartStdout)
		for scanner.Scan() {
			line := scanner.Text()
			if m := portRegex.FindStringSubmatch(line); len(m) == 2 {
				select {
				case cartPortCh <- m[1]:
				default:
				}
			}
		}
	}()

	var cartPort string
	select {
	case cartPort = <-cartPortCh:
	case <-time.After(25 * time.Second):
		t.Fatal("timed out waiting for cartservice to bind ephemeral port")
	}
	cartAddr := "127.0.0.1:" + cartPort

	// 4. Real frontend (Go) on ephemeral HTTP port connected to cartservice
	fePort := allocateEphemeralPort(t)
	feURL := fmt.Sprintf("http://127.0.0.1:%d", fePort)

	feCmd := exec.Command(frontendBinPath)
	feCmd.Dir = frontendSrcDir
	feCmd.Env = append(os.Environ(),
		"LISTEN_ADDR=127.0.0.1",
		fmt.Sprintf("PORT=%d", fePort),
		"ENABLE_PROFILER=0",
		"ENABLE_TRACING=0",
		"PRODUCT_CATALOG_SERVICE_ADDR="+catLis.Addr().String(),
		"CART_SERVICE_ADDR="+cartAddr,
		"CURRENCY_SERVICE_ADDR=127.0.0.1:1",
		"RECOMMENDATION_SERVICE_ADDR=127.0.0.1:1",
		"CHECKOUT_SERVICE_ADDR=127.0.0.1:1",
		"SHIPPING_SERVICE_ADDR=127.0.0.1:1",
		"AD_SERVICE_ADDR=127.0.0.1:1",
		"SHOPPING_ASSISTANT_SERVICE_ADDR=127.0.0.1:1",
	)
	if err := feCmd.Start(); err != nil {
		t.Fatalf("failed to start frontend: %v", err)
	}
	t.Cleanup(func() {
		if feCmd.Process != nil {
			_ = feCmd.Process.Kill()
			_ = feCmd.Wait()
		}
	})

	// Wait for /_healthz
	healthDeadline := time.Now().Add(15 * time.Second)
	healthy := false
	for time.Now().Before(healthDeadline) {
		resp, err := http.Get(feURL + "/_healthz")
		if err == nil {
			_ = resp.Body.Close()
			if resp.StatusCode == http.StatusOK {
				healthy = true
				break
			}
		}
		time.Sleep(100 * time.Millisecond)
	}
	if !healthy {
		t.Fatalf("frontend did not become healthy at %s/_healthz", feURL)
	}

	return &ephemeralStack{
		redisContainer: redisC,
		redisEndpoint:  redisEndpoint,
		frontendURL:    feURL,
	}
}

// [TC-INT-10] Substructure S4 (Main Flow): frontend HTTP -> cartservice gRPC -> Redis real.
func TestTC_INT_10_FrontendToCartServiceToRedisPersistenceFlow(t *testing.T) {
	stack := bootEphemeralStack(t)

	jar, err := cookiejar.New(nil)
	if err != nil {
		t.Fatalf("failed to create cookie jar: %v", err)
	}
	httpClient := &http.Client{
		Jar:     jar,
		Timeout: 10 * time.Second,
		CheckRedirect: func(_ *http.Request, _ []*http.Request) error {
			return http.ErrUseLastResponse
		},
	}

	form := url.Values{}
	form.Set("product_id", "OLJCESPC7Z")
	form.Set("quantity", "3")

	resp, err := httpClient.PostForm(stack.frontendURL+"/cart", form)
	if err != nil {
		t.Fatalf("[TC-INT-10] POST /cart failed: %v", err)
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusFound {
		body, _ := io.ReadAll(resp.Body)
		t.Fatalf("[TC-INT-10] expected HTTP 302 Found, got %d: %s", resp.StatusCode, string(body))
	}

	parsedURL, _ := url.Parse(stack.frontendURL)
	var sessionID string
	for _, c := range jar.Cookies(parsedURL) {
		if c.Name == "shop_session-id" {
			sessionID = c.Value
			break
		}
	}
	if sessionID == "" {
		t.Fatal("[TC-INT-10] expected shop_session-id cookie to be assigned by frontend")
	}

	// Oracle verification directly against the real Redis container
	rdb := redis.NewClient(&redis.Options{Addr: stack.redisEndpoint})
	defer rdb.Close()

	ctx := context.Background()
	rawBytes, err := rdb.HGet(ctx, sessionID, "data").Bytes()
	if err != nil {
		t.Fatalf("[TC-INT-10] expected session key %q in Redis, got error: %v", sessionID, err)
	}

	var persistedCart pb.Cart
	if err := proto.Unmarshal(rawBytes, &persistedCart); err != nil {
		t.Fatalf("[TC-INT-10] failed to unmarshal protobuf Cart from Redis: %v", err)
	}

	if persistedCart.GetUserId() != sessionID {
		t.Fatalf("[TC-INT-10] expected Cart.UserId=%q, got %q", sessionID, persistedCart.GetUserId())
	}
	if len(persistedCart.GetItems()) != 1 ||
		persistedCart.GetItems()[0].GetProductId() != "OLJCESPC7Z" ||
		persistedCart.GetItems()[0].GetQuantity() != 3 {
		t.Fatalf("[TC-INT-10] unexpected Cart items in Redis: %+v", persistedCart.GetItems())
	}
}

// [TC-INT-11] Substructure S4 (Error Flow): Fault injection stopping Redis mid-flow yields structured HTTP 500.
func TestTC_INT_11_FaultInjection_RedisStopReturnsControlledHTTP500(t *testing.T) {
	stack := bootEphemeralStack(t)
	ctx := context.Background()

	// Fault injection: stop the ephemeral Redis container while frontend & cartservice are up
	if err := stack.redisContainer.Stop(ctx, nil); err != nil {
		t.Fatalf("[TC-INT-11] failed to stop Redis container: %v", err)
	}

	httpClient := &http.Client{Timeout: 25 * time.Second}
	form := url.Values{}
	form.Set("product_id", "OLJCESPC7Z")
	form.Set("quantity", "1")

	resp, err := httpClient.PostForm(stack.frontendURL+"/cart", form)
	if err != nil {
		t.Fatalf("[TC-INT-11] POST /cart failed at transport level: %v", err)
	}
	defer resp.Body.Close()

	bodyBytes, _ := io.ReadAll(resp.Body)
	body := string(bodyBytes)

	if resp.StatusCode != http.StatusInternalServerError {
		t.Fatalf("[TC-INT-11] expected HTTP 500 Internal Server Error, got %d: %s", resp.StatusCode, body)
	}
	if !strings.Contains(body, "failed to add to cart") && !strings.Contains(body, "Internal Server Error") {
		t.Fatalf("[TC-INT-11] expected structured error page from frontend, got: %s", body)
	}
}
