package s2_checkout_shipping_test

import (
	"context"
	"fmt"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"sync"
	"testing"
	"time"

	checkoutpb "github.com/GoogleCloudPlatform/microservices-demo/src/checkoutservice/genproto"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"
)

var shippingBinaryPath string

func TestMain(m *testing.M) {
	tmpDir, err := os.MkdirTemp("", "s2-shipping-bin-*")
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to create temp dir: %v\n", err)
		os.Exit(1)
	}
	defer os.RemoveAll(tmpDir)

	binName := "shippingservice"
	if runtime.GOOS == "windows" {
		binName += ".exe"
	}
	shippingBinaryPath = filepath.Join(tmpDir, binName)

	shippingSrcDir, err := filepath.Abs(filepath.Join("..", "..", "..", "src", "shippingservice"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to resolve shippingservice dir: %v\n", err)
		os.Exit(1)
	}

	buildCmd := exec.Command("go", "build", "-o", shippingBinaryPath, ".")
	buildCmd.Dir = shippingSrcDir
	if out, err := buildCmd.CombinedOutput(); err != nil {
		fmt.Fprintf(os.Stderr, "failed to build shippingservice: %v\n%s\n", err, string(out))
		os.Exit(1)
	}

	os.Exit(m.Run())
}

func getEphemeralPort(t *testing.T) int {
	t.Helper()
	l, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to allocate ephemeral port: %v", err)
	}
	defer l.Close()
	return l.Addr().(*net.TCPAddr).Port
}

func startRealShippingProcess(t *testing.T) (string, *exec.Cmd) {
	t.Helper()
	port := getEphemeralPort(t)
	addr := fmt.Sprintf("127.0.0.1:%d", port)

	cmd := exec.Command(shippingBinaryPath)
	cmd.Env = append(os.Environ(),
		fmt.Sprintf("PORT=%d", port),
		"DISABLE_TRACING=1",
		"DISABLE_PROFILER=1",
		"DISABLE_STATS=1",
	)
	if err := cmd.Start(); err != nil {
		t.Fatalf("failed to start real shippingservice process: %v", err)
	}

	t.Cleanup(func() {
		if cmd.Process != nil {
			_ = cmd.Process.Kill()
			_ = cmd.Wait()
		}
	})

	// Wait until the real TCP socket accepts connections
	deadline := time.Now().Add(10 * time.Second)
	for time.Now().Before(deadline) {
		conn, err := net.DialTimeout("tcp", addr, 200*time.Millisecond)
		if err == nil {
			_ = conn.Close()
			return addr, cmd
		}
		time.Sleep(50 * time.Millisecond)
	}
	t.Fatalf("shippingservice did not open TCP socket on %s in time", addr)
	return "", nil
}

type delayedShippingServer struct {
	checkoutpb.UnimplementedShippingServiceServer
	mu    sync.Mutex
	delay time.Duration
}

func (s *delayedShippingServer) GetQuote(ctx context.Context, _ *checkoutpb.GetQuoteRequest) (*checkoutpb.GetQuoteResponse, error) {
	s.mu.Lock()
	d := s.delay
	s.mu.Unlock()
	if d > 0 {
		select {
		case <-time.After(d):
		case <-ctx.Done():
			return nil, status.FromContextError(ctx.Err()).Err()
		}
	}
	return &checkoutpb.GetQuoteResponse{
		CostUsd: &checkoutpb.Money{CurrencyCode: "USD", Units: 8, Nanos: 990000000},
	}, nil
}

func startDelayedShippingServer(t *testing.T, delay time.Duration) (net.Listener, *grpc.Server) {
	t.Helper()
	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to bind ephemeral TCP listener: %v", err)
	}
	srv := grpc.NewServer()
	checkoutpb.RegisterShippingServiceServer(srv, &delayedShippingServer{delay: delay})
	go func() { _ = srv.Serve(lis) }()
	t.Cleanup(func() {
		srv.Stop()
		_ = lis.Close()
	})
	return lis, srv
}

func dialCheckoutToShipping(t *testing.T, target string) *grpc.ClientConn {
	t.Helper()
	conn, err := grpc.NewClient(target, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatalf("failed to create gRPC client: %v", err)
	}
	t.Cleanup(func() { _ = conn.Close() })
	return conn
}

// [TC-INT-04] Substructure S2: checkoutservice client <-> real shippingservice process over ephemeral TCP.
func TestTC_INT_04_QuoteAndShipOrderOverEphemeralTCP(t *testing.T) {
	addr, _ := startRealShippingProcess(t)
	conn := dialCheckoutToShipping(t, addr)
	client := checkoutpb.NewShippingServiceClient(conn)

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	address := &checkoutpb.Address{
		StreetAddress: "Calle 45 #26-85",
		City:          "Bogota",
		State:         "DC",
		Country:       "Colombia",
		ZipCode:       111321,
	}
	items := []*checkoutpb.CartItem{
		{ProductId: "OLJCESPC7Z", Quantity: 2},
		{ProductId: "66VCHSJNUP", Quantity: 1},
	}

	quoteResp, err := client.GetQuote(ctx, &checkoutpb.GetQuoteRequest{
		Address: address,
		Items:   items,
	})
	if err != nil {
		t.Fatalf("[TC-INT-04] GetQuote failed: %v", err)
	}
	if quoteResp.GetCostUsd().GetCurrencyCode() != "USD" ||
		quoteResp.GetCostUsd().GetUnits() != 8 ||
		quoteResp.GetCostUsd().GetNanos() != 990000000 {
		t.Fatalf("[TC-INT-04] unexpected quote: %+v", quoteResp.GetCostUsd())
	}

	// Empty items should return $0.00
	zeroQuote, err := client.GetQuote(ctx, &checkoutpb.GetQuoteRequest{Address: address, Items: nil})
	if err != nil {
		t.Fatalf("[TC-INT-04] empty GetQuote failed: %v", err)
	}
	if zeroQuote.GetCostUsd().GetUnits() != 0 || zeroQuote.GetCostUsd().GetNanos() != 0 {
		t.Fatalf("[TC-INT-04] expected $0.00 for empty items, got %+v", zeroQuote.GetCostUsd())
	}

	shipResp, err := client.ShipOrder(ctx, &checkoutpb.ShipOrderRequest{
		Address: address,
		Items:   items,
	})
	if err != nil {
		t.Fatalf("[TC-INT-04] ShipOrder failed: %v", err)
	}
	if shipResp.GetTrackingId() == "" {
		t.Fatal("[TC-INT-04] expected non-empty tracking ID from real shippingservice")
	}
}

// [TC-INT-05] Substructure S2: network timeout enforcement & forced TCP socket disconnect.
func TestTC_INT_05_NetworkTimeoutAndForcedSocketDisconnect(t *testing.T) {
	// Part A: Timeout control (server latency 250ms, client deadline 50ms)
	lis, _ := startDelayedShippingServer(t, 250*time.Millisecond)
	conn := dialCheckoutToShipping(t, lis.Addr().String())
	client := checkoutpb.NewShippingServiceClient(conn)

	shortCtx, cancel := context.WithTimeout(context.Background(), 50*time.Millisecond)
	defer cancel()

	_, err := client.GetQuote(shortCtx, &checkoutpb.GetQuoteRequest{
		Address: &checkoutpb.Address{City: "Medellin"},
		Items:   []*checkoutpb.CartItem{{ProductId: "OLJCESPC7Z", Quantity: 1}},
	})
	if status.Code(err) != codes.DeadlineExceeded {
		t.Fatalf("[TC-INT-05] expected DeadlineExceeded on timeout, got %v (err=%v)", status.Code(err), err)
	}

	// Part B: Forced TCP socket termination on real shippingservice process
	addr, cmd := startRealShippingProcess(t)
	realConn := dialCheckoutToShipping(t, addr)
	realClient := checkoutpb.NewShippingServiceClient(realConn)

	// Confirm healthy before fault
	okCtx, okCancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer okCancel()
	if _, err := realClient.GetQuote(okCtx, &checkoutpb.GetQuoteRequest{
		Address: &checkoutpb.Address{City: "Cali"},
		Items:   []*checkoutpb.CartItem{{ProductId: "OLJCESPC7Z", Quantity: 1}},
	}); err != nil {
		t.Fatalf("[TC-INT-05] pre-fault GetQuote failed: %v", err)
	}

	// Kill real shippingservice process to sever TCP socket
	_ = cmd.Process.Kill()
	_ = cmd.Wait()

	afterStopCtx, cancel2 := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel2()
	_, err = realClient.GetQuote(afterStopCtx, &checkoutpb.GetQuoteRequest{
		Address: &checkoutpb.Address{City: "Cali"},
		Items:   []*checkoutpb.CartItem{{ProductId: "OLJCESPC7Z", Quantity: 1}},
	})
	if status.Code(err) != codes.Unavailable {
		t.Fatalf("[TC-INT-05] expected Unavailable after TCP socket close, got %v (err=%v)", status.Code(err), err)
	}
}

// [EXP-MUT-03] Controlled Mutation Experiment 3 (Timeout Mismatch):
// When MUTATE_TIMEOUT_MISMATCH=1 is set, the caller reduces its timeout below the
// provider's real processing latency, proving the integration suite detects timeout mismatches.
func TestEXP_MUT_03_TimeoutMismatchExperiment(t *testing.T) {
	lis, _ := startDelayedShippingServer(t, 120*time.Millisecond)
	conn := dialCheckoutToShipping(t, lis.Addr().String())
	client := checkoutpb.NewShippingServiceClient(conn)

	clientTimeout := 2 * time.Second
	if os.Getenv("MUTATE_TIMEOUT_MISMATCH") == "1" {
		clientTimeout = 30 * time.Millisecond
	}

	ctx, cancel := context.WithTimeout(context.Background(), clientTimeout)
	defer cancel()

	_, err := client.GetQuote(ctx, &checkoutpb.GetQuoteRequest{
		Address: &checkoutpb.Address{City: "Bogota"},
		Items:   []*checkoutpb.CartItem{{ProductId: "OLJCESPC7Z", Quantity: 1}},
	})
	if err != nil {
		t.Fatalf("[EXP-MUT-03] Quote failed (timeout=%v): %v", clientTimeout, err)
	}
}
