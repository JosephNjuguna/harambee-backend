from fastapi import APIRouter

from features.payments.views import (
    daraja_callback_view,
    pledge_initiate_view,
    pledge_query_view,
    pledge_status_view,
)

router = APIRouter(tags=["Payments"])

router.add_api_route(
    "/webhooks/payments",
    daraja_callback_view,
    methods=["POST"],
    summary="Daraja (M-Pesa) callback",
)
router.add_api_route(
    "/initiate",
    pledge_initiate_view,
    methods=["POST"],
    status_code=201,
    summary="Start an M-Pesa STK push pledge",
)
router.add_api_route(
    "/pledges/{reference}/status",
    pledge_status_view,
    methods=["GET"],
    summary="Status of a pledge",
)
router.add_api_route(
    "/pledges/{reference}/query",
    pledge_query_view,
    methods=["GET"],
    summary="Ask Safaricom for a pledge's status (debugging)",
)
