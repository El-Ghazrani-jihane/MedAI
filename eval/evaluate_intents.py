"""Jeu synthétique, non clinique : mesurer sans masquer les inconnus."""
import argparse, json, sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path("/app") if Path("/app/app").is_dir() else Path(__file__).resolve().parents[1]/"api"))
from app.services.classifier import Classifier, rule_labels

def rules(text):
    labels = rule_labels(text)
    return "arret_cardiaque" if "arret_cardiaque" in labels else labels[0] if len(labels)==1 else None

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--with-ollama",action="store_true")
    args=p.parse_args()
    if args.with_ollama:
        from app.config import settings
        classifier=Classifier(settings.OLLAMA_BASE_URL,settings.OLLAMA_MODEL,settings.OLLAMA_TIMEOUT_SECONDS)
    rows=[json.loads(x) for x in Path(__file__).with_name("intents.jsonl").read_text(encoding="utf-8").splitlines()]
    total=defaultdict(lambda:[0,0]); misses=[]
    for row in rows:
        actual=classifier.classify(row["text"])[0] if args.with_ollama else rules(row["text"])
        for key in ("all",row["language"],row["expected"] or "unknown"):
            total[key][0]+=int(actual==row["expected"]);total[key][1]+=1
        if actual!=row["expected"]:
            misses.append({**row,"actual":actual})
    print(json.dumps({"mode":"rules+ollama" if args.with_ollama else "rules_only",
        "sample":"synthetic_not_clinically_validated", "metrics":{key:{"correct":x[0],"total":x[1],"accuracy":round(x[0]/x[1],3)} for key,x in total.items()},
        "errors":misses},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
