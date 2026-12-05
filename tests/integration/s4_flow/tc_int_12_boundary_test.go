package s4_flow_test

import (
	"context"
	"errors"
	"net/http"
	"net/http/cookiejar"
	"net/url"
	"testing"
	"time"

	pb "github.com/GoogleCloudPlatform/microservices-demo/src/frontend/genproto"
	"github.com/redis/go-redis/v9"
	"google.golang.org/protobuf/proto"
)

// [TC-INT-12] Substructure S4 (Boundary values at C0): the quantity limits (1..10) and the required
// product_id of POST /cart, observed on the other side of the chain, in the real Redis behind the
// real cartservice. A rejected request (422) must leave nothing persisted; an accepted one (302)
// must persist exactly the requested quantity.
func TestTC_INT_12_AddToCartQuantityBoundariesAcrossHTTPBoundary(t *testing.T) {
	stack := bootEphemeralStack(t)

	rdb := redis.NewClient(&redis.Options{Addr: stack.redisEndpoint})
	t.Cleanup(func() { _ = rdb.Close() })

	cases := []struct {
		name          string
		productID     string
		quantity      string
		wantStatus    int
		wantPersisted int32 // 0: nothing may reach Redis
	}{
		{"quantity_0_below_lower_bound", "OLJCESPC7Z", "0", http.StatusUnprocessableEntity, 0},
		{"quantity_1_lower_bound", "OLJCESPC7Z", "1", http.StatusFound, 1},
		{"quantity_10_upper_bound", "OLJCESPC7Z", "10", http.StatusFound, 10},
		{"quantity_11_above_upper_bound", "OLJCESPC7Z", "11", http.StatusUnprocessableEntity, 0},
		{"product_id_missing", "", "1", http.StatusUnprocessableEntity, 0},
	}

	for _, tc := range cases {
		tc := tc
		t.Run(tc.name, func(t *testing.T) {
			// Each case uses its own cookie jar, hence its own session id and its own Redis key.
			jar, err := cookiejar.New(nil)
			if err != nil {
				t.Fatalf("[TC-INT-12] failed to create cookie jar: %v", err)
			}
			client := &http.Client{
				Jar:     jar,
				Timeout: 10 * time.Second,
				CheckRedirect: func(_ *http.Request, _ []*http.Request) error {
					return http.ErrUseLastResponse
				},
			}

			form := url.Values{}
			form.Set("product_id", tc.productID)
			form.Set("quantity", tc.quantity)

			resp, err := client.PostForm(stack.frontendURL+"/cart", form)
			if err != nil {
				t.Fatalf("[TC-INT-12] POST /cart failed: %v", err)
			}
			defer resp.Body.Close()

			if resp.StatusCode != tc.wantStatus {
				t.Fatalf("[TC-INT-12] quantity=%q product_id=%q: expected HTTP %d, got %d",
					tc.quantity, tc.productID, tc.wantStatus, resp.StatusCode)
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
				t.Fatal("[TC-INT-12] expected shop_session-id cookie to be assigned by frontend")
			}

			// Oracle on the receiving side: the real Redis behind the real cartservice.
			rawBytes, err := rdb.HGet(context.Background(), sessionID, "data").Bytes()
			if tc.wantPersisted == 0 {
				if !errors.Is(err, redis.Nil) {
					t.Fatalf("[TC-INT-12] rejected request must not persist a cart; HGet returned err=%v bytes=%d",
						err, len(rawBytes))
				}
				return
			}
			if err != nil {
				t.Fatalf("[TC-INT-12] expected cart for session %q in Redis, got error: %v", sessionID, err)
			}

			var persistedCart pb.Cart
			if err := proto.Unmarshal(rawBytes, &persistedCart); err != nil {
				t.Fatalf("[TC-INT-12] failed to unmarshal protobuf Cart from Redis: %v", err)
			}
			if len(persistedCart.GetItems()) != 1 ||
				persistedCart.GetItems()[0].GetProductId() != "OLJCESPC7Z" ||
				persistedCart.GetItems()[0].GetQuantity() != tc.wantPersisted {
				t.Fatalf("[TC-INT-12] expected one item OLJCESPC7Z x%d in Redis, got %+v",
					tc.wantPersisted, persistedCart.GetItems())
			}
		})
	}
}
