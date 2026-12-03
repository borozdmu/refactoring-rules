"""Собирает проверяемые метрики из сохранённых ответов. Python 3."""
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / "cases.json").read_text())
RATES = {"qwen3.8-27b": (31.01, 206.50, 3.10), "deepseek-v4.1-flash-1017": (243.20, 486.40, 58.70),
         "glm-5.3-flash": (74.64, 248.55, 7.46)}

def tariff(row):
    if row["provider"] == "local":
        return 0.0
    usage = row.get("usage") or {}
    if "prompt_tokens" not in usage or "completion_tokens" not in usage:
        return None
    rates = next((v for k, v in RATES.items() if k in row["model"].lower()), None)
    if rates is None:
        return None
    input_price, output_price, cache_price = rates
    hit = (usage.get("prompt_tokens_details") or {}).get("cached_tokens",0) or 0
    return ((usage["prompt_tokens"] - hit) * input_price + hit * cache_price +
            usage["completion_tokens"] * output_price) / 1_000_000

def main():
    print("# Практические результаты\n")
    print("Два разных задания на область, по два прогона каждого. Качество — верные поля из 16. "
          "Задание зачтено целиком при четырёх верных полях. Время — от отправки до полного ответа, "
          "медиана в секундах по успешным запросам. Расход — сумма за четыре запроса по опубликованной ставке.\n")
    print("| Модель | Область | Попыток | Ответов | Полей верно | Полностью верно | Медиана, с | Токены вход / выход | Расход, ₽ |")
    print("|---|---|---:|---:|---:|---:|---:|---|---:|")
    for filename in sorted((HERE / "results").glob("*.jsonl")):
        rows = [json.loads(line) for line in filename.read_text().splitlines() if line.strip()]
        for track in dict.fromkeys(case["track"] for case in CASES):
            ids = {case["id"] for case in CASES if case["track"] == track}
            group = [row for row in rows if row["case"] in ids]
            if not group:
                continue
            ok = [r for r in group if "error" not in r]
            costs = [tariff(r) for r in group]
            money = f"{sum(costs):.5f}" if all(c is not None for c in costs) else "н/д"
            latency = f'{statistics.median(r["seconds"] for r in ok):.2f}' if ok else "—"
            tokens = [sum(r["usage"].get(k,0) for r in ok) for k in ("prompt_tokens","completion_tokens")]
            fields = sum(r["points"] for r in group)
            whole = sum(r["points"] == 4 for r in group)
            print(f'| {group[0]["model"]} | {track} | {len(group)} | {len(ok)} | {fields}/{4*len(group)} | {whole}/{len(group)} | {latency} | {tokens[0]} / {tokens[1]} | {money} |')

if __name__ == "__main__":
    main()
