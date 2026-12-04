#!/usr/bin/env python3
"""Демонстрационные данные группы (12 студентов, 6 учебных недель):
активность в среде и оценки за лабораторные. Используются для аналитики,
пока реальные студенты не начали работу в среде."""
import csv, json, random, pathlib, sys
random.seed(15)
out=pathlib.Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=True)
students=[f"student{i:02d}" for i in range(1,13)]
weeks=[f"Неделя {i}" for i in range(1,7)]
act=[]; grades=[]
for s in students:
    eng=random.uniform(.45,1.0)
    for wi,wk in enumerate(weeks):
        k=eng*(0.8+0.07*wi)
        act.append([s,wk,round(random.gauss(5,1.5)*k)+1,max(0,round(random.gauss(3,1.2)*k)),max(0,round(random.gauss(4,2)*k)),max(0,round(random.gauss(1.5,1)*k))])
    lr=[min(10,max(3,round(random.gauss(3+6*eng,1.3)))) for _ in range(3)]
    test=min(30,max(10,round(random.gauss(8+19*eng,3.5))))
    grades.append([s,*lr,test])
with open(out/"activity_weekly.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["Студент","Неделя","Входы","Загрузки_файлов","Правки_документов","Комментарии"]); w.writerows(act)
with open(out/"grades.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["Студент","ЛР1 (10)","ЛР2 (10)","ЛР3 (10)","Тест (30)"]); w.writerows(grades)
json.dump({"students":students,"weeks":weeks,"activity":act,"grades":grades},open(out/"demo.json","w",encoding="utf-8"),ensure_ascii=False)
print("ok", len(act), len(grades))
