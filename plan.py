"""Builds plan.json: a year of story ideas. Every idea is a situation x a turn x a fresh object, and no pair is ever used twice."""
import random,json,collections
R=random.Random(2027)
K={
'tragedy':dict(solo=.5,sit="""she keeps paying his phone bill so his voicemail never disappears
he still sets out two cups every morning
she finds his handwriting on something she was about to throw away
he returns to the place they were supposed to meet on the last day
she wears his coat on the first cold day of the year
he cooks her recipe and gets one thing wrong on purpose
she finally cleans out his car
he takes the trip they had planned, alone
a birthday gift arrives that he ordered before he died
she listens to the voice notes she never opened
he sits in her seat at the cinema for the first time
she meets the person his kindness saved
he finds the list she made in the hospital
their last argument was about something tiny
she is asked for an emergency contact and still says his name
he plants what she left in a drawer
she finishes the thing he was building for her
he learns the song she always hummed
the doctor gave them ninety days and they planned ninety small things
she forgets the sound of his laugh and goes looking for it
he promised to come home for dinner and the road was icy
she keeps their anniversary booking anyway
his memory is fading and he is hiding it from her
he was away on duty when she needed him most""",tw="""the message was meant to be found much later, when it would hurt less
he had asked a friend to keep doing one small thing for her
the last words were ordinary, and that makes them perfect
the thing she thought he forgot was the thing he prepared
a stranger had been listening the whole time
he knew he was ill and spent the time teaching her to live without him
the joke he always told was the last thing he left her
she had been doing the same thing for him in secret
the mistake turns out to be the best memory
it was never about the object, it was about being waited for
he had forgiven her long before she asked
she says out loud the sentence she never got to say
the other person kept a record of every good day
he left permission to be happy again
the delay that annoyed her gave them ten more minutes together
the ordinary Tuesday turns out to be the happiest day
someone else is now loved because of what he taught her
the note has only three words and they are exactly right
she realises she has become the brave one
the promise is kept in a way nobody expected
his last plan was for her, not for himself
the unfinished thing is more beautiful unfinished"""),
'winback':dict(solo=0,sit="""she is packing and he has until the taxi comes
she has signed the papers and he has not
he missed the one evening she asked him not to miss
she found out he lied about losing his job
he chose his friends over her on the worst day of her year
she is about to accept a job in another country
he broke the promise he made at their wedding
she caught him still following his ex
he said something cruel in front of her family
they have not spoken for three weeks
she gave the ring back in an envelope
he let her carry the whole house while he watched
she says she loves him but does not like him any more
he comes back after a year and she has changed the locks
she overheard what he told his brother about her
he spent their savings without telling her
she is tired of being the only one who apologises
he forgot to pick her up from the hospital
he always says tomorrow
she has met someone kinder, only as a friend, and it scared her
he never once defended her to his mother
she asked for space and he actually gave it
they only talk about bills
he realised it the day the house went quiet""",tw="""he does not ask her to stay, he shows what he already changed
he repeats her exact words back from years ago, he was listening after all
he admits the real reason, and it is fear
he names what he did, plainly, with no excuse
she sets one clear condition and he has already done it
he offers to carry her bags and means it
he has been going to therapy and never used it as an argument
she realises she also stopped trying
he brings back the exact thing she lost because of him
he says he will be sorry even if she leaves, and she believes it
she says no for now, and he thanks her for the truth
he asks a question nobody has asked her in years
he learned the one thing he always refused to learn
she tests whether he will interrupt and for the first time he waits
he quit the thing that kept taking him away
he apologises to her mother first
he gives her the power to decide and a date to answer
he remembers the small thing, not the big one
he stops defending himself in the middle of a sentence
she laughs by accident and that is the door opening
he wrote down every time she asked for help
he does not promise forever, he promises Tuesday"""),
'fix':dict(solo=0,sit="""they fight about the dishes but it is not about the dishes
he goes silent when he is angry
she keeps score of everything
they sleep back to back
his phone is always face down
she says I'm fine and is not
he gives solutions when she wants to be heard
she compares him with her friend's husband
he jokes when things get serious
they have not been on a date for a year
she apologises for everything, even for crying
he hides money problems to look strong
she reads his tone, he reads her silence
his family comes first every weekend
she earns more and he feels small
they argue by text from the next room
he never says thank you because he thinks she knows
she wants to talk at midnight, he shuts down
one wants to move city, the other is afraid to say no
they keep bringing up an old mistake
he feels like a guest in his own home
she plans everything and is exhausted""",tw="""they try one rule: hold hands while arguing
the real sentence is I am scared, not I am angry
he asks do you want help or do you want a hug
they swap sides and argue for each other
she says what she needs in one short sentence
he comes back after ten minutes, exactly as he promised
they find they were both trying to protect the other
the complaint was a request all along
they write it down and read it out loud and it sounds silly
he thanks her for something from seven years ago
she lets him do it badly and does not fix it
they agree it is them against the problem
he says I was wrong before she finishes
she admits she never told him, she only hoped he would notice
they put both phones in the oven, not switched on
one ordinary question every night changes everything
he hears himself sounding like his father and stops
she realises she was fighting someone from her past
they start again with hello, my name is
an apology with three parts, what I did, what it did, what changes"""),
'sweet':dict(solo=0,sit="""she finds a hidden receipt and thinks the worst
he acts strange for a whole week
she says yes before he asks
he gets the wedding speech completely wrong
they pretend to be strangers on a first date
he learned her language in secret
she returns the same lost umbrella for the third time
a wrong number turned into three hundred calls
he brings the wrong flowers every single time
she teaches him to dance in the kitchen
he is terrible at surprises
they meet in the same queue every morning
her grandmother sends her to check if he is serious
he writes reviews of their dates
she bets he cannot stay silent for a minute
he is ten years late with one sentence
he fixes everything except the thing she asked for
they were at the same concert years before they met""",tw="""she had known the secret the whole time
the mistake was how he kept an excuse to come back
he was more nervous than she was
the evidence points to something kind
they had met once before and one of them remembers
she asks him first
he kept every ticket
the wrong thing becomes their tradition
the bet was a trick to hear I love you
the stranger who helped him was her father
he practiced on the neighbour's dog
she wrote the same sentence on the same day
the small lie hid a big promise
it took him nine attempts and she counted
the plan fails and the failure is better
the answer was in his pocket for a year
she had saved him a seat before she knew his name
both of them are pretending not to cry"""),}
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
    solo=R.choice('LM') if R.random()<K[c]['solo'] else '-'
    if pr=='ring' and c=='fix': pr='-'
    out.append(dict(n=len(out)+1,cat=c,sit=s,turn=t,obj=o,job=R.choice(WHO),set=st,prop=pr,solo=solo,chip=R.choice(CH[c])))
print(len(out));assert len({(x['sit'],x['turn']) for x in out})==len(out);json.dump(out,open('plan.json','w'),separators=(',',':'))
