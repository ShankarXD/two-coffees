"""Builds plan.json: a year of story ideas. Every idea is a situation x a turn x a fresh object, and no pair is ever used twice."""
import random,json,collections
R=random.Random(2027)
K={
'tragedy':dict(solo=.6,sit="""the man who caused the crash that killed her husband knocks on her door
a stranger is crying at her husband's grave
the hospital returns a bag of his things, and there is something inside she has never seen
she finds out she is pregnant one week after his funeral
his phone rings, and the caller does not know he died
his wife made him promise something on her last day, and today he breaks it
a woman arrives with a child who has his eyes
he died the day they were supposed to get divorced
his best friend finally says what really happened that night
her wedding dress is ready, but he is gone
a bank calls about an account he opened in her name
the nurse who was with him at the end comes to see her
she gets a letter from the person who received his heart
he was a firefighter and went back in one more time
she was angry and did not answer his last call
he raised her daughter as his own, and now he is gone
his mother blames her for his death
he left a video that says, play this if you ever want to marry again
she finds the plane tickets he hid for her birthday
the doctor says he has one week, and he has not told her
she died giving birth, and today their daughter turns eighteen
he comes back to the house where she used to wait for him""",tw="""he knew he was going to die and spent his last days protecting her
his last words were about her, and she never knew
the person she hated was the person who held his hand
he had already forgiven everyone, and he wrote it down
he gave his life for someone, and that person has become good because of it
he had asked someone to look after her in secret
what looked like cheating was him saying goodbye to his family
he had changed his mind and was on his way home to her
she was the reason he was never afraid
he paid for her future with everything he had
the last thing he bought was for her
he left her permission to love again
the accident was not her fault, and now somebody finally tells her
she was the only one he told the truth
the promise was made to hurt him less
he had been proud of her all along and told everybody except her
the child was one he had saved, not one he had hidden
his last message was sent, but it only arrives today
she did say goodbye, and he heard it
he chose to stay with her instead of going to the hospital
someone is alive today because of him"""),
'winback':dict(solo=0,sit="""she is at the airport and he has ten minutes
she is about to marry another man
he comes back from prison for something he did not do
she sees him for the first time since he left without a word
she found out he was married before
he lied about his job for a whole year
she has a new man, and he has just met him
he sold the house without telling her
she is signing the divorce papers in front of him
he forgot their son at school on the day it mattered
she heard him say he regrets marrying her
he comes to return her key
he chose his mother over her in front of everyone
she lost the baby and he was not there
he gave away the money for their wedding
she was in hospital and he did not come
he disappeared for three days
she caught him packing in the middle of the night
he told her family the secret she trusted him with
he asks for one last dance before she leaves
she finds the ring he bought and it is not her size
she says yes to another country and no to him""",tw="""he left to protect her from something dangerous he owed
he took the blame for her brother
he already changed the one thing she asked, before knowing she would come back
she misheard, and he was talking about something else
her own family hid his letters from her
he was in the next hospital bed and nobody told her
he gave everything he had to pay for her mother's treatment
he says the truth even though it will make her leave
he does not ask her to stay, he asks her to be happy
she was the one who made the first mistake, and he never told anyone
he waited at the wrong place for a whole night
the other man tells her to go back to him
he had been too ashamed to say he lost his job
he learned to be a father before asking to be a husband again
she says no, and he stays kind, and that changes her mind
their child is the one who brought them together
he was scared of becoming his own father
he wrote to her every week and never sent it
the ring was for his mother to give to her
he has only one reason, and it is a simple sorry
he finally stands up for her in front of everyone"""),
'fix':dict(solo=0,sit="""she says she wants a divorce, on an ordinary evening
he reads her diary and finds his own name
she earns more than him, and his friends laugh at him
he has not touched her hand in a year
she found out he cries alone in the car
he wants children and she does not
she caught him lying about where he goes on Sundays
he says he is not in love any more
she gave up her career for him and today she says it
his mother moves in without asking
he invited his ex to their dinner
she slept in another room for a month
he shouted at her in front of their child
she kept a secret bank account for years
he never came to her mother's funeral
she tells him she kissed someone else
he finds pills she never told him about
they lost everything they saved in one day
she says their daughter is afraid of him
he forgot the day her father died
she hears him tell a stranger he is single
he refuses to go to the doctor""",tw="""the secret was to surprise the other, and it went wrong
they were both pretending to be strong for each other
the real reason is something that happened when they were a child
the secret money was for leaving a violent past, long before him
he was afraid she would leave if she knew he was ill
she only wanted him to ask her to stay
he was visiting her sick father in secret
he had said sorry a hundred times, but never out loud
they find out they both wrote the same letter
the child tells them what they could not say
he goes to learn how to be better, and he hid it because he was ashamed
the fight was never about money, it was about being alone
she says the thing nobody ever asked her
he was paying back a debt that belonged to her family
he hears how his words sound when she repeats them
she forgives him, but with one condition
they decide to begin again as if they had just met
he was carrying the blame for something that was not his fault
one of them was told a lie by a friend
the doctor's news changes what is important
he gives up the thing he loves most, and she stops him"""),
'sweet':dict(solo=0,sit="""a stranger pays for her dinner every month
she is hired to pretend to be his wife for one day
they were married as a joke, and it was legal
he falls in love with the voice of a wrong number
her father interviews him like a policeman
he says yes at the wrong wedding
she finds her own photo in his wallet, from before they met
they are stuck together for one night after a terrible date
he is the boy who bullied her at school
she catches him talking to her cat about marriage
he pretends to be rich to impress her
she pretends to be poor to test him
their mothers planned the whole thing
she wins the bet and he must marry her
he has been late to every date, and tonight she finds out why
she is his doctor, his boss, and his blind date
he proposes to her in front of the wrong family
he returns a lost phone and knows everything about her
she lies that she is married so he will leave her alone
the taxi driver who took her to her wedding is the one she remembers""",tw="""he knew from the first minute and played along
she had loved him for years and never said it
the poor one was rich and the rich one was poor
he was saving money for her dream, not for his own
he had been trying to say sorry since they were at school
her father had chosen him already
they had saved each other's life once without knowing
the lie becomes true
she asks him to marry her first
he had the same ring in his pocket the whole time
the secret helper was her late father's friend
he learned her language to speak to her grandmother
she knew his name because her mother had prayed for him
the worst date is the one they tell their children about
he gives back the money and keeps the memory
both of them hired someone to spy on the other
he was the one who sent the flowers every year
she kept the first thing he ever gave her
the stranger was her brother testing him
he says the wrong name, and it is the name for their future dog
it was his last day in the city, and he stayed"""),}
OBJ="""a broken umbrella;a chipped blue mug;a bus ticket;one red glove;a jar of coins;a burnt cake;a yellow raincoat;an old radio;a spare key;a crossword with one empty line;a recipe card;a cracked watch;a paper boat;a wool scarf;a train timetable;a box of matches;a photo with a corner missing;a library book eleven years late;a hospital wristband;a piano with one dead key;a grocery list;a lamp that only he can fix;a birthday candle;a pair of reading glasses;a voicemail;a goldfish;a map with a circle on it;a sewing kit;a lost earring;a lemon tree;a parking ticket;a mixtape;a wedding shoe;a sticky note on the mirror;a cold cup of tea;a garden bench;a bicycle bell;a suitcase with a broken wheel;a door that never closes properly;a jar of honey;a snow globe;a hotel soap;a crossed-out calendar;a fishing hat;a paint tin;a chess set missing a queen;a night bus;a dentist appointment;a loaf of bread;a pencil drawing;a cheap plastic ring;a torn concert ticket;a football shirt;an unpaid bill;a string of lights;a thermos;a pillow;a cactus;a borrowed pen;a kite;a tin of buttons;a postcard;a passport photo;a shopping trolley;a violin case;a slice of pizza;a smoke alarm;a laundry basket;a raffle ticket;a dog lead;a window left open;a half-finished puzzle;a pot of soup;a flat tyre;a ladder;a vending machine;a torch;a tent;a jumper two sizes too big;a bar of chocolate;a lighthouse;a stopped clock;a ferry ticket;a rubber duck;a fridge magnet;an elevator;a balcony;a tax form;a taxi receipt;a toothbrush;a marathon number;a bowl of cherries;a church bell;a seashell;a lunchbox;a train seat;a camera with one photo left;a teapot;a name tag;a broken string of pearls""".split(';')
WHO="""a nurse on night shifts;a primary school teacher;a bus driver;a baker who starts at four;a paramedic;a carpenter;an accountant;a pilot;a librarian;a chef;a firefighter;a taxi driver;an architect;a florist;a journalist;a truck driver;a music teacher;a soldier back from duty;a vet;a waiter studying at night;a fisherman;a tailor;a lawyer;a postman;a photographer;a mechanic;a surgeon;a barista;a farmer;a translator""".split(';')
CH={'tragedy':['WIDOWED AT 34','MARRIED 9 YEARS','ENGAGED','TOGETHER 6 YEARS','ONE YEAR LATER','MARRIED 5 YEARS'],'winback':['MARRIED 6 YEARS','SEPARATED','ENGAGED, THEN NOT','TOGETHER 4 YEARS','DIVORCED 1 YEAR','MARRIED 11 YEARS'],'fix':['MARRIED 3 YEARS','TOGETHER 5 YEARS','MARRIED 8 YEARS','NEWLY MARRIED','MARRIED 12 YEARS','LIVING TOGETHER'],'sweet':['DATING 3 MONTHS','FIRST DATE, AGE 29','ENGAGED','MARRIED 2 YEARS','OLD FRIENDS, 31','MARRIED 7 YEARS']}
SETS=['rooftop','beach','rain','park','kitchen','station'];PROPS=['book','letter','phone','ring','-']
pool={}
for c,k in K.items():
    a,b=[x.strip().split('\n') for x in(k['sit'],k['tw'])];p=[(s,t) for s in a for t in b];R.shuffle(p);pool[c]=p;print(c,len(a),len(b),len(p))
order=['tragedy','winback','fix','tragedy','winback','sweet','fix'];out=[];ls,lt,lo=[collections.deque(maxlen=n) for n in(17,16,60)];pc=pp=None
while any(pool.values()):
    c=order[len(out)%7]
    if not pool[c]: c=max(pool,key=lambda q:len(pool[q]))
    j=next((j for j,(s,t) in enumerate(pool[c]) if s not in ls and t not in lt),None)
    if j is None: c=max(pool,key=lambda q:len(pool[q]));j=next((j for j,(s,t) in enumerate(pool[c]) if s not in ls and t not in lt),0)
    s,t=pool[c].pop(j);ls.append(s);lt.append(t);o=R.choice([x for x in OBJ if x not in lo]);lo.append(o)
    st=R.choice([x for x in SETS if x!=pc]);pr=R.choice([x for x in PROPS if x!=pp or x=='-']);pc,pp=st,pr
    solo=R.choice('MML') if R.random()<K[c]['solo'] else '-'
    if pr=='ring' and c=='fix': pr='-'
    out.append(dict(n=len(out)+1,cat=c,sit=s,turn=t,obj=o,job=R.choice(WHO),set=st,prop=pr,solo=solo,chip=R.choice(CH[c])))
print(len(out));assert len({(x['sit'],x['turn']) for x in out})==len(out);json.dump(out,open('plan.json','w'),separators=(',',':'))
