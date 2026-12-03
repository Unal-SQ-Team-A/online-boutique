using System;
using System.Threading.Tasks;
using cartservice.cartstore;
using cartservice.services;
using Grpc.Core;
using Hipstershop;
using Microsoft.Extensions.Caching.Distributed;
using Microsoft.Extensions.Caching.StackExchangeRedis;
using Microsoft.Extensions.Options;
using StackExchange.Redis;
using Testcontainers.Redis;
using Xunit;

namespace IntegrationTests.S1CartRedis;

/// <summary>
/// Substructure S1 (Data Store): cartservice (.NET) &lt;-&gt; Redis (ephemeral Testcontainers).
/// Every test boots a fresh redis:alpine container on a dynamic port and tears it down cleanly.
/// </summary>
public class CartRedisIntegrationTests
{
    private static RedisContainer BuildEphemeralRedis() =>
        new RedisBuilder()
            .WithImage("redis:alpine")
            .Build();

    private static (cartservice.services.CartService Service, RedisCartStore Store, RedisCache Cache) BuildCartService(string connectionString)
    {
        var cache = new RedisCache(Options.Create(new RedisCacheOptions
        {
            Configuration = connectionString
        }));
        var store = new RedisCartStore(cache);
        var service = new cartservice.services.CartService(store);
        return (service, store, cache);
    }

    private sealed class DummyServerCallContext : ServerCallContext
    {
        protected override string MethodCore => "Test";
        protected override string HostCore => "localhost";
        protected override string PeerCore => "127.0.0.1";
        protected override DateTime DeadlineCore => DateTime.UtcNow.AddMinutes(1);
        protected override Metadata RequestHeadersCore => new Metadata();
        protected override System.Threading.CancellationToken CancellationTokenCore => default;
        protected override Metadata ResponseTrailersCore => new Metadata();
        protected override Status StatusCore { get; set; }
        protected override WriteOptions? WriteOptionsCore { get; set; }
        protected override AuthContext AuthContextCore => new AuthContext(string.Empty, new System.Collections.Generic.Dictionary<string, System.Collections.Generic.List<AuthProperty>>());
        protected override ContextPropagationToken CreatePropagationTokenCore(ContextPropagationOptions? options) => throw new NotSupportedException();
        protected override Task WriteResponseHeadersAsyncCore(Metadata responseHeaders) => Task.CompletedTask;
    }

    [Fact]
    [Trait("TestCase", "TC-INT-01")]
    public async Task TC_INT_01_SmokeConnectivityOnEphemeralPort()
    {
        await using var redis = BuildEphemeralRedis();
        await redis.StartAsync();

        var connStr = redis.GetConnectionString();
        var mappedPort = redis.GetMappedPublicPort(6379);
        Assert.True(mappedPort > 0, "Testcontainers must assign a dynamic ephemeral port.");

        using var oracle = await ConnectionMultiplexer.ConnectAsync(connStr);
        var pong = await oracle.GetDatabase().PingAsync();
        Assert.True(pong >= TimeSpan.Zero);

        var (service, store, cache) = BuildCartService(connStr);
        using (cache)
        {
            Assert.True(store.Ping());
            var emptyCart = await service.GetCart(new GetCartRequest { UserId = "smoke-user" }, new DummyServerCallContext());
            Assert.Empty(emptyCart.Items);
        }
    }

    [Fact]
    [Trait("TestCase", "TC-INT-02")]
    public async Task TC_INT_02_PersistenceAndProtobufDeserializationVerifiedByRedisOracle()
    {
        await using var redis = BuildEphemeralRedis();
        await redis.StartAsync();

        var connStr = redis.GetConnectionString();
        const string userId = "user-s1-persistence";
        const string productId = "OLJCESPC7Z";

        var (service, _, cache) = BuildCartService(connStr);
        using (cache)
        {
            // Act: add item twice through the real CartService -> RedisCartStore -> Redis
            await service.AddItem(new AddItemRequest
            {
                UserId = userId,
                Item = new CartItem { ProductId = productId, Quantity = 2 }
            }, new DummyServerCallContext());

            await service.AddItem(new AddItemRequest
            {
                UserId = userId,
                Item = new CartItem { ProductId = productId, Quantity = 3 }
            }, new DummyServerCallContext());

            // Assert 1 (Oracle on the connector/receiver side): query Redis directly
            using var oracle = await ConnectionMultiplexer.ConnectAsync(connStr);
            var db = oracle.GetDatabase();
            Assert.True(await db.KeyExistsAsync(userId), $"Expected key '{userId}' to exist in Redis.");

            // Microsoft.Extensions.Caching.StackExchangeRedis stores payload in Hash field "data"
            RedisValue rawPayload = await db.HashGetAsync(userId, "data");
            Assert.True(rawPayload.HasValue, "Expected Redis hash field 'data' to contain serialized protobuf bytes.");

            byte[] bytes = rawPayload!;
            var oracleCart = Cart.Parser.ParseFrom(bytes);
            Assert.Equal(userId, oracleCart.UserId);
            var item = Assert.Single(oracleCart.Items);
            Assert.Equal(productId, item.ProductId);
            Assert.Equal(5, item.Quantity);

            // Assert 2: GetCart deserializes the persisted bytes consistently
            var fetched = await service.GetCart(new GetCartRequest { UserId = userId }, new DummyServerCallContext());
            Assert.Equal(userId, fetched.UserId);
            var fetchedItem = Assert.Single(fetched.Items);
            Assert.Equal(productId, fetchedItem.ProductId);
            Assert.Equal(5, fetchedItem.Quantity);
        }
    }

    [Fact]
    [Trait("TestCase", "TC-INT-03")]
    public async Task TC_INT_03_FaultInjection_RedisStopReturnsControlledRpcException()
    {
        await using var redis = BuildEphemeralRedis();
        await redis.StartAsync();

        var connStr = redis.GetConnectionString();
        const string userId = "user-s1-fault";

        var (service, _, cache) = BuildCartService(connStr);
        using (cache)
        {
            // Seed valid state before fault injection
            await service.AddItem(new AddItemRequest
            {
                UserId = userId,
                Item = new CartItem { ProductId = "66VCHSJNUP", Quantity = 1 }
            }, new DummyServerCallContext());

            // Fault Injection: stop the ephemeral Redis container mid-flight
            await redis.StopAsync();

            var addEx = await Assert.ThrowsAsync<RpcException>(() =>
                service.AddItem(new AddItemRequest
                {
                    UserId = userId,
                    Item = new CartItem { ProductId = "66VCHSJNUP", Quantity = 1 }
                }, new DummyServerCallContext()));

            Assert.Equal(StatusCode.FailedPrecondition, addEx.StatusCode);

            var getEx = await Assert.ThrowsAsync<RpcException>(() =>
                service.GetCart(new GetCartRequest { UserId = userId }, new DummyServerCallContext()));

            Assert.Equal(StatusCode.FailedPrecondition, getEx.StatusCode);
        }
    }
}
