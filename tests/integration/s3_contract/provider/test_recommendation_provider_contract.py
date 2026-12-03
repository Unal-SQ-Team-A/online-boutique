"""Substructure S3 (Provider Side): recommendationservice honors consumer-driven contract."""

from concurrent import futures
import json
import os
import sys
from unittest.mock import MagicMock, patch

import grpc
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
REC_SERVICE_DIR = os.path.join(REPO_ROOT, "src", "recommendationservice")
CONTRACT_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "contract_recommendation.json"))

if REC_SERVICE_DIR not in sys.path:
    sys.path.insert(0, REC_SERVICE_DIR)

import demo_pb2  # noqa: E402
import demo_pb2_grpc  # noqa: E402
import recommendation_server  # noqa: E402
from recommendation_server import RecommendationService  # noqa: E402


def _load_contract() -> dict:
    with open(CONTRACT_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _start_ephemeral_recommendation_server(catalog_ids: list[str]):
    """Boots the real RecommendationService gRPC server on an ephemeral 127.0.0.1:0 port."""
    mock_catalog_stub = MagicMock()
    mock_catalog_stub.ListProducts.return_value = demo_pb2.ListProductsResponse(
        products=[demo_pb2.Product(id=pid) for pid in catalog_ids]
    )

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=2))
    demo_pb2_grpc.add_RecommendationServiceServicer_to_server(RecommendationService(), server)
    port = server.add_insecure_port("127.0.0.1:0")
    server.start()
    return server, port, mock_catalog_stub


def test_tc_int_08_provider_honors_filtering_and_cardinality_contract() -> None:
    """[TC-INT-08] Provider honors filtering of input product_ids and max cardinality <= 5 over real gRPC."""
    contract = _load_contract()
    invariants = contract["invariants"]
    interaction = contract["interactions"][0]

    server, port, catalog_stub = _start_ephemeral_recommendation_server(interaction["catalog_product_ids"])
    try:
        with patch.object(recommendation_server, "product_catalog_stub", catalog_stub, create=True):
            with grpc.insecure_channel(f"127.0.0.1:{port}") as channel:
                stub = demo_pb2_grpc.RecommendationServiceStub(channel)
                req = demo_pb2.ListRecommendationsRequest(
                    user_id=interaction["request"]["user_id"],
                    product_ids=interaction["request"]["product_ids"],
                )
                resp = stub.ListRecommendations(req, timeout=3.0)

        returned_ids = list(resp.product_ids)
        assert len(returned_ids) <= invariants["max_provider_recommendations"]
        assert len(returned_ids) == invariants["max_provider_recommendations"]
        if invariants["exclude_input_ids"]:
            assert not set(returned_ids).intersection(set(interaction["request"]["product_ids"]))
        if invariants["no_duplicates"]:
            assert len(returned_ids) == len(set(returned_ids))
    finally:
        server.stop(grace=0)


def test_tc_int_09_provider_returns_empty_when_all_products_filtered() -> None:
    """[TC-INT-09] Provider returns empty product_ids when all catalog items are excluded."""
    contract = _load_contract()
    interaction = contract["interactions"][1]

    server, port, catalog_stub = _start_ephemeral_recommendation_server(interaction["catalog_product_ids"])
    try:
        with patch.object(recommendation_server, "product_catalog_stub", catalog_stub, create=True):
            with grpc.insecure_channel(f"127.0.0.1:{port}") as channel:
                stub = demo_pb2_grpc.RecommendationServiceStub(channel)
                req = demo_pb2.ListRecommendationsRequest(
                    user_id=interaction["request"]["user_id"],
                    product_ids=interaction["request"]["product_ids"],
                )
                resp = stub.ListRecommendations(req, timeout=3.0)

        assert list(resp.product_ids) == []
    finally:
        server.stop(grace=0)
