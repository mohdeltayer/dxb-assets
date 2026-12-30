P5,XS,PC,S2='PS5','Xbox Series','PC','Switch 2'
ALL4=[P5,XS,S2,PC]; ALL3=[P5,XS,PC]
V={
'2026':dict(title=('أكبر ألعاب','2026'),hook='من Resident Evil إلى GTA VI',ask='ما لعبة العام عندكم؟',star='gta',fill=('pragmata','wolverine','rer'),games=[
 ('rer','Resident Evil Requiem','فبراير','لعبة العام في Golden Joystick','CAPCOM'),
 ('crimson','Crimson Desert','مارس','أكثر من 7 ملايين نسخة','Pearl Abyss'),
 ('pragmata','PRAGMATA','أبريل','أكثر من 3 ملايين نسخة','CAPCOM'),
 ('subnautica','Subnautica 2','مايو','من أعلى الألعاب الجديدة إيرادًا على Steam','Unknown Worlds'),
 ('forza','Forza Horizon 6','مايو','الأولى إيرادًا بين جديد Steam بحسب تقديرات','Xbox'),
 ('bond','007 First Light','مايو','أكثر من 5 ملايين نسخة','IO Interactive'),
 ('onimusha','Onimusha: Way of the Sword','سبتمبر','أكثر من مليوني نسخة','CAPCOM'),
 ('wolverine',"Marvel's Wolverine",'سبتمبر','الأعلى مبيعًا في أمريكا في سبتمبر','PlayStation'),
 ('fc27','EA SPORTS FC 27','سبتمبر','من أعلى الألعاب الجديدة إيرادًا على Steam','EA'),
 ('ace8','ACE COMBAT 8','أكتوبر','الأسرع مبيعًا في السلسلة','Bandai Namco'),
 ('mw4','Call of Duty: Modern Warfare 4','أكتوبر','الأعلى مبيعًا في أمريكا في أكتوبر','Activision'),
 ('pbz','Phantom Blade Zero','أكتوبر','4 ملايين نسخة في 72 ساعة','S-GAME'),
 ('ocarina','Zelda: Ocarina of Time','نوفمبر','5.2 مليون نسخة في 4 أيام','Nintendo'),
 ('gta','Grand Theft Auto VI','نوفمبر','لعبة العام في The Game Awards','Rockstar Games')]),
'2027':dict(title=('أكبر ألعاب','2027'),hook='12 لعبة بمواعيد مؤكدة و3 بلا موعد',ask='أي لعبة تنتظرون أكثر؟',star='gow',fill=('kirby','ff7','gow'),games=[
 ('sth','Stranger Than Heaven','15 يناير',ALL3,'SEGA'),
 ('metroid','Metroid Ravenous','28 يناير',[S2],'Nintendo'),
 ('metro','Metro 2039','4 فبراير',ALL3,'Deep Silver'),
 ('tomb','Tomb Raider: Legacy of Atlantis','12 فبراير',ALL4,'Amazon Games'),
 ('p4r','Persona 4 Revival','18 فبراير',ALL3,'ATLUS'),
 ('fable','Fable','23 فبراير',ALL3,'Xbox'),
 ('kirby','Kirby and the World Beyond','4 مارس',[S2],'Nintendo'),
 ('dusk','The Duskbloods','18 مارس',[S2],'FromSoftware'),
 ('exodus','EXODUS','7 أبريل',ALL3,'Wizards of the Coast'),
 ('ff7','FINAL FANTASY VII REVELATION','8 أبريل',ALL4,'Square Enix'),
 ('inj','Injustice 3','27 أبريل',ALL4,'Warner Bros. Games'),
 ('gow','God of War Laufey','20 مايو',[P5],'PlayStation'),
 ('verv','Resident Evil Veronica','خريف 2027، بلا يوم محدد',ALL4,'CAPCOM'),
 ('kh4','KINGDOM HEARTS IV','أواخر 2027، بلا يوم محدد',ALL4,'Square Enix'),
 ('pkmn','Pokémon Winds and Waves','2027، بلا يوم محدد',[S2],'The Pokémon Company')]),
}
UNDATED={'verv','kh4','pkmn'}
BPM=122; BEAT=60/BPM; INTRO,STEP,OUTRO=8,6,6      # in beats
