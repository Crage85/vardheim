"""python new.py <characters folder>/<name>   starts a character from the working example"""
import sys,shutil,re
from pathlib import Path
if len(sys.argv)<2: sys.exit(__doc__)
F=Path(sys.argv[1]); n=F.name
if not re.fullmatch(r'[a-z][a-z0-9_]*',n): sys.exit('Use a short lower-case name such as frost_troll.')
if (F/'source'/'character.py').exists(): sys.exit(f'{F} already has a character. Pick another name.')
(F/'source'/'ref').mkdir(parents=True,exist_ok=True); t=(Path(__file__).parent/'template'/'character.py').read_text(encoding='utf8').replace("NAME='example_raider'; TITLE='Example Raider'",f"NAME='{n}'; TITLE='{n.replace('_',' ').title()}'"); (F/'source'/'character.py').write_text(t,encoding='utf8')
print(f'Started {F}\nNext: put the pictures in {F/"source"/"ref"}, then edit {F/"source"/"character.py"}')
