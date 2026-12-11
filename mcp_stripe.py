from fastmcp import FastMCP
import stripe
import os
import dotenv
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("stripe-mcp")
mcp = FastMCP("Stripe Server")
dotenv.load_dotenv()
stripe.api_key = os.getenv("stripe_api_key")

#Read-only tool
@mcp.tool()
def get_charge(charge_id: str):
    """
    Retrieve details of an existing Stripe charge using its charge ID. This operation is read-only and does not modify any data in Stripe.

    Args:
        charge_id (str): The ID of the charge to retrieve.
    """
    try:
        charge = stripe.Charge.retrieve(charge_id)

        logger.info("Charge retrieved successfully.")

        return {
            "id": charge.id,
            "amount": charge.amount,
            "currency": charge.currency,
            "status": charge.status,
            "amount_refunded": charge.amount_refunded
        }

    except stripe.StripeError:
        logger.exception("Stripe charge retrieval failed.")
        raise


# Refund tool
@mcp.tool()
def create_refund(charge_id: str, amount: int):
    """
    Request a refund for an existing Stripe charge.

    Amount is specified in the smallest currency unit.
    Refunds above the configured approval threshold
    must not execute without explicit authorization.

    Args:
        charge_id: Stripe charge ID.
        amount: Refund amount in cents.

    Returns:
        Refund operation result.
    """
    pass


# 6. Start MCP server
if __name__ == "__main__":
    mcp.run()


