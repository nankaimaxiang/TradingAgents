from openai import OpenAI

API_KEY = "sk-cp-DHcKMpZvk9c1zvHvFLdpxUTicE0mzaKnCLGwWHGDU6A5wp6qw2UoHFON1rJgiW0vpvlLxEvFW_ANO6PPq61T7GBRufuAWzG1Csu9QmOJg6V6hZQPfHERXfI"
BASE_URL = "https://api.minimax.chat/v1"

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

resp = client.chat.completions.create(
    model="MiniMax-M2.5",
    messages=[{"role": "user", "content": "你好，请用一句话介绍一下自己"}],
    max_tokens=50
)
print("✅ 连通成功！")
print("模型:", resp.model)
print("回复:", resp.choices[0].message.content)
