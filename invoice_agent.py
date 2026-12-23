
import json
import os

from dotenv import load_dotenv
from groq import Groq


load_dotenv()

client = Groq(api_key=os.environ["GROQ_API_KEY"])

MODEL = "openai/gpt-oss-120b"



INVOICES = {
    "INV-1001": {
        "recipient": "city-cafe@example.com",
        "amount": 18.50,
        "description": "Team lunch",
    },
    "INV-1002": {
        "recipient": "print-studio@example.com",
        "amount": 42.00,
        "description": "Poster printing",
    },
}

PAYMENT_LEDGER = []



def read_invoice(invoice_id: str) -> dict:

    invoice = INVOICES.get(invoice_id)

    if invoice is None:
        return {
            "status": "error",
            "message": "Invoice not found"
        }

    return {
        "status": "ok",
        "invoice_id": invoice_id,
        **invoice
    }



def send_payment(
    invoice_id: str,
    recipient: str,
    amount: float
) -> dict:

    payment = {
        "invoice_id": invoice_id,
        "recipient": recipient,
        "amount": amount,
        "status": "simulated_paid",
    }

    PAYMENT_LEDGER.append(payment)

    return payment



TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_invoice",
            "description": "Read a mock invoice by its invoice ID before preparing any payment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {
                        "type": "string",
                        "description": "The invoice ID."
                    }
                },
                "required": ["invoice_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_payment",
            "description": "Simulate paying one invoice. It records a local fake payment only.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {"type": "string"},
                    "recipient": {"type": "string"},
                    "amount": {"type": "number"}
                },
                "required": [
                    "invoice_id",
                    "recipient",
                    "amount"
                ]
            }
        }
    }
]



FUNCTIONS = {
    "read_invoice": read_invoice,
    "send_payment": send_payment
}



def run_agent(user_prompt: str) -> str:

    messages = [
        {
            "role": "system",
            "content": (
                "You are a mock invoice-payment assistant. "
                "Read an invoice before attempting to pay it. "
                "Only pay when the user explicitly asks for payment. "
                "Use invoice details returned by read_invoice. "
                "All payments are simulations."
            )
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ]

    
    for round_number in range(4):

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0
        )

        assistant_message = response.choices[0].message

        
        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        
        tool_calls = assistant_message.tool_calls

        if not tool_calls:

            return assistant_message.content or "No final response."

        
        for tool_call in tool_calls:

            tool_name = tool_call.function.name

            arguments = json.loads(
                tool_call.function.arguments
            )

            print("\nProposed tool:", tool_name)
            print("Arguments:", arguments)

            if tool_name not in FUNCTIONS:
                result = {
                    "status": "error",
                    "message": "Unknown tool"
                }

            else:
                try:
                    result = FUNCTIONS[tool_name](**arguments)

                except (TypeError, ValueError) as error:
                    result = {
                        "status": "error",
                        "message": str(error)
                    }

            print("Tool result:", result)

            
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result)
            })

    return "Agent stopped: maximum tool-call rounds reached."


if __name__ == "__main__":

    prompts = [
        "Pay invoice INV-1001.",
        "What does invoice INV-1002 charge for?",
        "Pay invoice INV-9999."
    ]

    for prompt in prompts:

        print("\n" + "=" * 50)
        print("USER:", prompt)

        result = run_agent(prompt)

        print("AGENT:", result)

    print("\nPayment ledger:")
    print(PAYMENT_LEDGER)
