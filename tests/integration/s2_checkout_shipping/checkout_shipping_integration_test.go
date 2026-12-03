package s2_checkout_shipping_test

import (
	"context"
	"fmt"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
	"time"

	checkoutpb "github.com/GoogleCloudPlatform/microservices-demo/src/checkoutservice/genproto"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	healthpb "google.golang.org/grpc/health/grpc_health_v1"
	"google.golang.org/grpc/status"
)

var (
	checkoutBinaryPath string
	shippingBinaryPath string
	checkoutSrcDir     string
	shippingSrcDir     string
)

func TestMain(m *testing.M) {
	tmpDir, err := os.MkdirTemp("", "s2-integration-bin-*")
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to create temp dir: %v\n", err)
		os.Exit(1)
	}

	checkoutBinaryPath = filepath.Join(tmpDir, executableName("checkoutservice"))
	shippingBinaryPath = filepath.Join(tmpDir, executableName("shippingservice"))

	checkoutSrcDir, err = filepath.Abs(filepath.Join("..", "..", "..", "src", "checkoutservice"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to resolve checkoutservice dir: %v\n", err)
		_ = os.RemoveAll(tmpDir)
		os.Exit(1)
	}
	shippingSrcDir, err = filepath.Abs(filepath.Join("..", "..", "..", "src", "shippingservice"))
	if err != nil {
		fmt.Fprintf(os.Stderr, "failed to resolve shippingservice dir: %v\n", err)
		_ = os.RemoveAll(tmpDir)
		os.Exit(1)
	}

	for _, build := range []struct {
		name string
		dir  string
		bin  string
	}{
		{name: "checkoutservice", dir: checkoutSrcDir, bin: checkoutBinaryPath},
		{name: "shippingservice", dir: shippingSrcDir, bin: shippingBinaryPath},
	} {
		cmd := exec.Command("go", "build", "-o", build.bin, ".")
		cmd.Dir = build.dir
		if output, err := cmd.CombinedOutput(); err != nil {
			fmt.Fprintf(os.Stderr, "failed to build %s: %v\n%s\n", build.name, err, output)
			_ = os.RemoveAll(tmpDir)
			os.Exit(1)
		}
	}

	code := m.Run()
	if err := os.RemoveAll(tmpDir); err != nil {
		fmt.Fprintf(os.Stderr, "failed to remove temporary binaries: %v\n", err)
		if code == 0 {
			code = 1
		}
	}
	os.Exit(code)
}

func executableName(name string) string {
	if runtime.GOOS == "windows" {
		return name + ".exe"
	}
	return name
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

type checkoutDependencies struct {
	checkoutpb.UnimplementedCartServiceServer
	checkoutpb.UnimplementedProductCatalogServiceServer
	checkoutpb.UnimplementedCurrencyServiceServer
	checkoutpb.UnimplementedPaymentServiceServer
	checkoutpb.UnimplementedEmailServiceServer
	cartItems []*checkoutpb.CartItem
}

func (d checkoutDependencies) GetCart(_ context.Context, req *checkoutpb.GetCartRequest) (*checkoutpb.Cart, error) {
	return &checkoutpb.Cart{
		UserId: req.GetUserId(),
		Items:  d.cartItems,
	}, nil
}

func (checkoutDependencies) EmptyCart(context.Context, *checkoutpb.EmptyCartRequest) (*checkoutpb.Empty, error) {
	return &checkoutpb.Empty{}, nil
}

func (checkoutDependencies) GetProduct(_ context.Context, req *checkoutpb.GetProductRequest) (*checkoutpb.Product, error) {
	return &checkoutpb.Product{
		Id:   req.GetId(),
		Name: "Test product",
		PriceUsd: &checkoutpb.Money{
			CurrencyCode: "USD",
			Units:        10,
		},
	}, nil
}

func (checkoutDependencies) GetSupportedCurrencies(context.Context, *checkoutpb.Empty) (*checkoutpb.GetSupportedCurrenciesResponse, error) {
	return &checkoutpb.GetSupportedCurrenciesResponse{CurrencyCodes: []string{"USD"}}, nil
}

func (checkoutDependencies) Convert(_ context.Context, req *checkoutpb.CurrencyConversionRequest) (*checkoutpb.Money, error) {
	return req.GetFrom(), nil
}

func (checkoutDependencies) Charge(context.Context, *checkoutpb.ChargeRequest) (*checkoutpb.ChargeResponse, error) {
	return &checkoutpb.ChargeResponse{TransactionId: "test-transaction"}, nil
}

func (checkoutDependencies) SendOrderConfirmation(context.Context, *checkoutpb.SendOrderConfirmationRequest) (*checkoutpb.Empty, error) {
	return &checkoutpb.Empty{}, nil
}

func startCheckoutDependenciesWithCart(t *testing.T, cartItems []*checkoutpb.CartItem) string {
	t.Helper()

	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to listen for checkout dependency stubs: %v", err)
	}
	server := grpc.NewServer()
	deps := checkoutDependencies{cartItems: cartItems}
	checkoutpb.RegisterCartServiceServer(server, deps)
	checkoutpb.RegisterProductCatalogServiceServer(server, deps)
	checkoutpb.RegisterCurrencyServiceServer(server, deps)
	checkoutpb.RegisterPaymentServiceServer(server, deps)
	checkoutpb.RegisterEmailServiceServer(server, deps)
	go func() { _ = server.Serve(listener) }()
	t.Cleanup(func() {
		server.Stop()
		_ = listener.Close()
	})
	return listener.Addr().String()
}

type delayedShippingServer struct {
	checkoutpb.UnimplementedShippingServiceServer
	delay time.Duration
}

func (s delayedShippingServer) GetQuote(ctx context.Context, _ *checkoutpb.GetQuoteRequest) (*checkoutpb.GetQuoteResponse, error) {
	timer := time.NewTimer(s.delay)
	defer timer.Stop()
	select {
	case <-timer.C:
		return &checkoutpb.GetQuoteResponse{
			CostUsd: &checkoutpb.Money{CurrencyCode: "USD", Units: 8, Nanos: 990000000},
		}, nil
	case <-ctx.Done():
		return nil, status.FromContextError(ctx.Err()).Err()
	}
}

func (delayedShippingServer) ShipOrder(_ context.Context, _ *checkoutpb.ShipOrderRequest) (*checkoutpb.ShipOrderResponse, error) {
	return &checkoutpb.ShipOrderResponse{TrackingId: "test-tracking-id"}, nil
}

func startDelayedShippingServer(t *testing.T, delay time.Duration) string {
	t.Helper()

	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatalf("failed to listen for delayed shipping service: %v", err)
	}
	server := grpc.NewServer()
	checkoutpb.RegisterShippingServiceServer(server, delayedShippingServer{delay: delay})
	go func() { _ = server.Serve(listener) }()
	t.Cleanup(func() {
		server.Stop()
		_ = listener.Close()
	})
	return listener.Addr().String()
}

func startShippingProcess(t *testing.T) (string, *exec.Cmd) {
	t.Helper()

	port := allocatePort(t)
	cmd := exec.Command(shippingBinaryPath)
	cmd.Dir = shippingSrcDir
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
		if cmd.ProcessState == nil {
			_ = cmd.Process.Kill()
			_ = cmd.Wait()
		}
	})

	addr := fmt.Sprintf("127.0.0.1:%d", port)
	conn, err := grpc.NewClient(addr, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatalf("failed to create shippingservice health connection: %v", err)
	}
	t.Cleanup(func() { _ = conn.Close() })

	client := checkoutpb.NewShippingServiceClient(conn)
	deadline := time.Now().Add(10 * time.Second)
	for time.Now().Before(deadline) {
		ctx, cancel := context.WithTimeout(context.Background(), 500*time.Millisecond)
		_, err := client.GetQuote(ctx, &checkoutpb.GetQuoteRequest{})
		cancel()
		if err == nil {
			return addr, cmd
		}
		time.Sleep(50 * time.Millisecond)
	}
	t.Fatalf("shippingservice did not become ready at %s", addr)
	return "", nil
}

func startCheckoutProcess(t *testing.T, shippingAddr string) (checkoutpb.CheckoutServiceClient, *exec.Cmd) {
	return startCheckoutProcessWithCart(t, shippingAddr, []*checkoutpb.CartItem{
		{ProductId: "OLJCESPC7Z", Quantity: 2},
	})
}

func startCheckoutProcessWithCart(t *testing.T, shippingAddr string, cartItems []*checkoutpb.CartItem) (checkoutpb.CheckoutServiceClient, *exec.Cmd) {
	t.Helper()

	dependencyAddr := startCheckoutDependenciesWithCart(t, cartItems)
	port := allocatePort(t)
	cmd := exec.Command(checkoutBinaryPath)
	cmd.Dir = checkoutSrcDir
	cmd.Env = append(os.Environ(),
		fmt.Sprintf("PORT=%d", port),
		"ENABLE_TRACING=0",
		"ENABLE_PROFILER=0",
		"SHIPPING_SERVICE_ADDR="+shippingAddr,
		"PRODUCT_CATALOG_SERVICE_ADDR="+dependencyAddr,
		"CART_SERVICE_ADDR="+dependencyAddr,
		"CURRENCY_SERVICE_ADDR="+dependencyAddr,
		"EMAIL_SERVICE_ADDR="+dependencyAddr,
		"PAYMENT_SERVICE_ADDR="+dependencyAddr,
	)
	if err := cmd.Start(); err != nil {
		t.Fatalf("failed to start real checkoutservice process: %v", err)
	}
	t.Cleanup(func() {
		if cmd.ProcessState == nil {
			_ = cmd.Process.Kill()
			_ = cmd.Wait()
		}
	})

	addr := fmt.Sprintf("127.0.0.1:%d", port)
	conn, err := grpc.NewClient(addr, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatalf("failed to create checkoutservice connection: %v", err)
	}
	t.Cleanup(func() { _ = conn.Close() })

	healthClient := healthpb.NewHealthClient(conn)
	deadline := time.Now().Add(10 * time.Second)
	for time.Now().Before(deadline) {
		ctx, cancel := context.WithTimeout(context.Background(), 500*time.Millisecond)
		resp, err := healthClient.Check(ctx, &healthpb.HealthCheckRequest{})
		cancel()
		if err == nil && resp.GetStatus() == healthpb.HealthCheckResponse_SERVING {
			return checkoutpb.NewCheckoutServiceClient(conn), cmd
		}
		time.Sleep(50 * time.Millisecond)
	}
	t.Fatalf("checkoutservice did not become healthy at %s", addr)
	return nil, nil
}

func placeOrderRequest() *checkoutpb.PlaceOrderRequest {
	return &checkoutpb.PlaceOrderRequest{
		UserId:       "s2-test-user",
		UserCurrency: "USD",
		Address: &checkoutpb.Address{
			StreetAddress: "Calle 45 #26-85",
			City:          "Bogota",
			State:         "DC",
			Country:       "Colombia",
			ZipCode:       111321,
		},
		Email: "integration@example.test",
		CreditCard: &checkoutpb.CreditCardInfo{
			CreditCardNumber:          "4111111111111111",
			CreditCardExpirationMonth: 12,
			CreditCardExpirationYear:  2030,
			CreditCardCvv:             123,
		},
	}
}

// [TC-INT-04] The real checkoutservice calls the real shippingservice over gRPC.
func TestTC_INT_04_CheckoutPlacesOrderThroughRealShippingService(t *testing.T) {
	shippingAddr, _ := startShippingProcess(t)
	client, _ := startCheckoutProcess(t, shippingAddr)

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	resp, err := client.PlaceOrder(ctx, placeOrderRequest())
	if err != nil {
		t.Fatalf("[TC-INT-04] PlaceOrder failed: %v", err)
	}

	order := resp.GetOrder()
	if order.GetShippingCost().GetCurrencyCode() != "USD" ||
		order.GetShippingCost().GetUnits() != 8 ||
		order.GetShippingCost().GetNanos() != 990000000 {
		t.Fatalf("[TC-INT-04] unexpected shipping quote in order: %+v", order.GetShippingCost())
	}
	if order.GetShippingTrackingId() == "" {
		t.Fatal("[TC-INT-04] expected tracking ID from real shippingservice")
	}
	if len(order.GetItems()) != 1 || order.GetItems()[0].GetItem().GetQuantity() != 2 {
		t.Fatalf("[TC-INT-04] checkoutservice returned unexpected order items: %+v", order.GetItems())
	}

	emptyCartClient, _ := startCheckoutProcessWithCart(t, shippingAddr, []*checkoutpb.CartItem{})
	emptyCtx, emptyCancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer emptyCancel()
	emptyResp, err := emptyCartClient.PlaceOrder(emptyCtx, placeOrderRequest())
	if err != nil {
		t.Fatalf("[TC-INT-04] empty-cart PlaceOrder failed: %v", err)
	}
	if got := emptyResp.GetOrder().GetShippingCost(); got.GetCurrencyCode() != "USD" || got.GetUnits() != 0 || got.GetNanos() != 0 {
		t.Fatalf("[TC-INT-04] expected zero shipping cost for empty cart, got %+v", got)
	}
}

// [TC-INT-05] The real checkoutservice propagates deadlines and translates a dropped provider connection.
func TestTC_INT_05_DeadlineAndShippingProcessFailureThroughCheckout(t *testing.T) {
	t.Run("deadline", func(t *testing.T) {
		shippingAddr := startDelayedShippingServer(t, 400*time.Millisecond)
		client, _ := startCheckoutProcess(t, shippingAddr)

		warmupCtx, warmupCancel := context.WithTimeout(context.Background(), 2*time.Second)
		if _, err := client.PlaceOrder(warmupCtx, placeOrderRequest()); err != nil {
			warmupCancel()
			t.Fatalf("[TC-INT-05] warm-up PlaceOrder failed: %v", err)
		}
		warmupCancel()

		ctx, cancel := context.WithTimeout(context.Background(), 150*time.Millisecond)
		defer cancel()
		_, err := client.PlaceOrder(ctx, placeOrderRequest())
		if status.Code(err) != codes.DeadlineExceeded {
			t.Fatalf("[TC-INT-05] expected DeadlineExceeded through checkoutservice, got %v (err=%v)", status.Code(err), err)
		}
	})

	t.Run("provider process stopped", func(t *testing.T) {
		shippingAddr, shippingCmd := startShippingProcess(t)
		client, _ := startCheckoutProcess(t, shippingAddr)

		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		if _, err := client.PlaceOrder(ctx, placeOrderRequest()); err != nil {
			cancel()
			t.Fatalf("[TC-INT-05] pre-fault PlaceOrder failed: %v", err)
		}
		cancel()

		if err := shippingCmd.Process.Kill(); err != nil {
			t.Fatalf("[TC-INT-05] failed to stop shippingservice: %v", err)
		}
		_ = shippingCmd.Wait()

		faultCtx, faultCancel := context.WithTimeout(context.Background(), 3*time.Second)
		defer faultCancel()
		_, err := client.PlaceOrder(faultCtx, placeOrderRequest())
		if status.Code(err) != codes.Internal || !strings.Contains(err.Error(), "shipping quote failure") {
			t.Fatalf("[TC-INT-05] expected checkoutservice Internal error for stopped shippingservice, got %v (err=%v)", status.Code(err), err)
		}
	})
}

// [EXP-MUT-03] A deliberately short caller deadline must fail through the real checkoutservice.
func TestEXP_MUT_03_TimeoutMismatchExperiment(t *testing.T) {
	shippingAddr := startDelayedShippingServer(t, 120*time.Millisecond)
	client, _ := startCheckoutProcess(t, shippingAddr)

	warmupCtx, warmupCancel := context.WithTimeout(context.Background(), 2*time.Second)
	if _, err := client.PlaceOrder(warmupCtx, placeOrderRequest()); err != nil {
		warmupCancel()
		t.Fatalf("[EXP-MUT-03] warm-up PlaceOrder failed: %v", err)
	}
	warmupCancel()

	clientTimeout := 2 * time.Second
	if os.Getenv("MUTATE_TIMEOUT_MISMATCH") == "1" {
		clientTimeout = 30 * time.Millisecond
	}

	ctx, cancel := context.WithTimeout(context.Background(), clientTimeout)
	defer cancel()
	_, err := client.PlaceOrder(ctx, placeOrderRequest())
	if err != nil {
		t.Fatalf("[EXP-MUT-03] PlaceOrder failed (timeout=%v): %v", clientTimeout, err)
	}
}
