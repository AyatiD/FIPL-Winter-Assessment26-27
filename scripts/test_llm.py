from solution.llm import call_llm_json

data, tel = call_llm_json(
    "You reply only with a JSON object.",
    'Return {"module": "<one of finance, inventory, sales>", "why": "<short>"} '
    "for this ticket: 'Customer delivery blocked, credit limit exceeded.'",
)
print(data)
print(tel)