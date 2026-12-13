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
def create_refund(charge_id: str, amount: int) -> dict:
    """
    Create a refund for an existing Stripe charge.

    Amount is specified in the smallest currency unit.
    Refunds above $100 require human approval.

    Args:
        charge_id: Stripe charge ID.
        amount: Refund amount in cents.

    Returns:
        Refund status and details.
    """

    if isinstance(amount, bool) or not isinstance(amount, int):
        raise ValueError("Refund amount must be an integer.")

    if amount <= 0:
        raise ValueError("Refund amount must be greater than zero.")


    if amount > 10000:
        logger.warning("Refund requires human approval.")

        return {
            "status": "approval_required",
            "message": "Refund exceeds $100. Human approval is required.",
            "charge_id": charge_id,
            "requested_amount": amount
        }

    try:
   
        charge = stripe.Charge.retrieve(charge_id)

        # Step 4: Check refundable balance
        refundable_amount = charge.amount - charge.amount_refunded

        if charge.refunded or refundable_amount <= 0:
            raise ValueError("This charge has already been fully refunded.")

        if amount > refundable_amount:
            raise ValueError(
                f"Refund amount exceeds the refundable balance of {refundable_amount}."
            )

  
        refund = stripe.Refund.create(
            charge=charge_id,
            amount=amount
        )


        logger.info("Refund created successfully.")


        return {
            "status": refund.status,
            "refund_id": refund.id,
            "charge_id": charge_id,
            "amount": refund.amount,
            "currency": refund.currency
        }

    except stripe.StripeError:
        logger.exception("Stripe refund operation failed.")
        raise



if __name__ == "__main__":
    mcp.run()


