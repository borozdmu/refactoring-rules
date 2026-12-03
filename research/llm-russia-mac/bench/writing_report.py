import json
from pathlib import Path
from statistics import median
import summarize
base=Path(__file__).parent
verdicts=json.loads((base/'writing-grades.json').read_text())
print("# Письменные ответы\n")
print("Один ответ на задачу. В колонке критериев 1 означает выполнение, 0 — пропуск. Порядок соответствует [рубрике](writing.json). Время указано для полного вызова, расход рассчитан по токенам.\n")
print("| Модель | Тип | Критерии | Секунды | ₽ | Обоснование оценки |")
print("|---|---|---|---:|---:|---|")
for p in sorted((base/'results').glob('*.jsonl')):
    for line in p.read_text().splitlines():
        r=json.loads(line)
        if r['format']!='text':continue
        grades=verdicts.get(r['model'],{}).get(r['case'])
        if grades is None:continue
        mask,reason=grades
        fee=summarize.tariff(r)
        print(f"| {r['model']} | {r['case']} | {mask} | {r['seconds']:.2f} | {fee:.5f} | {reason} |" if fee is not None else f"| {r['model']} | {r['case']} | {mask} | {r['seconds']:.2f} | н/д | {reason} |")
