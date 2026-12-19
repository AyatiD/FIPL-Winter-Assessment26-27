from solution.llm import call_llm_json

data, tel = call_llm_json("Reply with a JSON object only.", 'Return {"ok": true}', retries=0)
print(data)
print(tel)