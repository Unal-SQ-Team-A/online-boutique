module github.com/GoogleCloudPlatform/microservices-demo/tests/integration/s2_checkout_shipping

go 1.26.0

require (
	github.com/GoogleCloudPlatform/microservices-demo/src/checkoutservice v0.0.0
	google.golang.org/grpc v1.83.2
)

require (
	golang.org/x/net v0.59.0 // indirect
	golang.org/x/sys v0.48.0 // indirect
	golang.org/x/text v0.42.0 // indirect
	google.golang.org/genproto/googleapis/rpc v0.0.0-20260825221802-da73d73af1c5 // indirect
	google.golang.org/protobuf v1.36.12 // indirect
)

replace (
	github.com/GoogleCloudPlatform/microservices-demo/src/checkoutservice => ../../../src/checkoutservice
	github.com/GoogleCloudPlatform/microservices-demo/src/shippingservice => ../../../src/shippingservice
)
