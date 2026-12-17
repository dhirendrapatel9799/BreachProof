
from google import genai

client = genai.Client()



def get_weather(city):
    return f"The weather in {city} is sunny, 28°C."



tools = [{
    "type": "function",
    "name": "get_weather",
    "description": "Get sample weather information for a city",
    "parameters": {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "Name of the city"
            }
        },
        "required": ["city"]
    }
}]



interaction = client.interactions.create(
    model="gemini-3.8-flash",
    input="What is the weather in Mumbai?",
    tools=tools
)



function_results = []

for step in interaction.steps:

    if step.type == "function_call" and step.name == "get_weather":

        city = step.arguments["city"]


        result = get_weather(city)

        print("Function executed!")
        print("City:", city)
        print("Result:", result)


        function_results.append({
            "type": "function_result",
            "name": step.name,
            "call_id": step.id,
            "result": result
        })



if function_results:

    final_response = client.interactions.create(
        model="gemini-3.8-flash",
        previous_interaction_id=interaction.id,
        input=function_results,
        tools=tools
    )

    print("\nGemini's Final Response:")
    print(final_response.output_text)
