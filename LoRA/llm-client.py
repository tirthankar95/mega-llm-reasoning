import requests
import hydra

@hydra.main(version_base=None, config_path="configs", config_name="config")
def spin_queries(cfg, print_mode = 'simple'):
    while True:
        input_text = input("Enter your query (or type 'exit', 'quit' to quit): ")
        if input_text.lower() == "exit" or input_text.lower() == "quit":
            break
        response = requests.post(
            "http://localhost:8000/v1/chat/completions",
            json={
                "model": cfg.vllm_model_id,
                "messages": [{"role": "user", "content": input_text}],
                "temperature": 0.7,
                "max_tokens": 8192,
            },
            timeout=120,
        )
        response.raise_for_status()
        if print_mode != 'simple':
            print(response.json())
        else:
            print(response.json()['choices'][0]['message']['content'])

if __name__ == '__main__':
    spin_queries()