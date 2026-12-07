1..5 | ForEach-Object { (Measure-Command { python .\src\main.py --completo }).TotalSeconds }
5,159289
4,6182643
4,7069249
4,6458033
4,6318193

Copy-Item .\TCC .\TCC_estresse -Recurse
python .\src\generator\synthetic_generator.py --count 40 --seed 123
1..5 | ForEach-Object { (Measure-Command { python .\src\main.py --completo }).TotalSeconds }
7,2599892
6,1814699
5,6094292
6,1804952
6,0396779

(Import-Csv .\data\processed\consolidado_projetos.csv).Count
1998

(Import-Csv .\data\processed\arquivos_xml.csv | Where-Object { $_.'Status de Leitura' -eq 'Lido com sucesso' }).Count
54

(Get-ChildItem .\data\synthetic -Filter *.xml).Count
50

(Import-Csv .\data\processed\arquivos_xml.csv).Count
54

Measure-Command { python -c "import pandas" }
Days              : 0
Hours             : 0
Minutes           : 0
Seconds           : 1
Milliseconds      : 269
Ticks             : 12691567
TotalDays         : 1,46893136574074E-05
TotalHours        : 0,000352543527777778
TotalMinutes      : 0,0211526116666667
TotalSeconds      : 1,2691567
TotalMilliseconds : 1269,1567