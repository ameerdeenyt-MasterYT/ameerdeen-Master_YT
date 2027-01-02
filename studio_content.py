# -*- coding: utf-8 -*-
"""Story templates and style upgrades for studio.py.

Each style has several 7-scene story templates. Every scene has:
  image : prompt for the base picture
  line  : narration line (becomes captions and voice)
  move  : what the character does one moment later (used with Agnes image
          editing to make the second frame, so the characters move)
The studio rotates templates by posting hour, so videos look different.
"""

import re
import threading
import unicodedata

_SOCCER_CLUB_LOCK = threading.RLock()


def _loop_scene(first_scene, line, move=None, voice=None):
    """Final scene that loops back to scene 1: same picture and action, callback line."""
    scene = dict(first_scene or {})
    scene["line"] = str(line or "").strip()
    scene["move"] = str(move if move is not None else scene.get("move") or "")
    scene["voice"] = voice if voice is not None else scene.get("voice")
    scene["loop"] = True
    return scene


def _sentence_end(text):
    text = str(text or "").strip()
    if not text:
        return ""
    return text if text[-1] in ".!?" else text + "."


# --------------------------------------------------------------------------
# Roblox "In this town" stories
# --------------------------------------------------------------------------

ROBLOX_RULE_1 = [
    {"image": "wide shot of a quiet Roblox town at night, every house dark, fog on the empty street, moody blue lighting, Jake in a black hoodie standing at his bedroom window in the foreground looking out",
     "line": "In this town, {idea}",
     "move": "Jake pulls the curtain back and leans closer to the window as the old street lamp flickers twice and thick fog rolls across the road"},
    {"image": "Roblox teenager Jake with dark spiky hair in a black hoodie sitting on his bed in a dark bedroom, looking at a glowing alarm clock, moonlight through the window",
     "line": "Everyone said the rule was true. But Jake did not believe it, so one night he went outside to test it.",
     "move": "Jake leans forward and reaches out to touch the glowing alarm clock, eyes wide and mouth open in shock"},
    {"image": "Roblox teenager Jake in a black hoodie quietly opening the front door of his house and stepping outside into the dark street",
     "line": "He quietly opened the front door and stepped outside. Just one quick look, he told himself.",
     "move": "Jake fully steps outside onto the porch and turns his head left and right nervously, holding the door behind him"},
    {"image": "a mysterious dark silhouette figure standing at the end of a foggy Roblox street under a street lamp, Jake in a black hoodie watching from a distance",
     "line": "Then he saw it. A dark figure stood at the end of the street... and slowly said: Jake? Is that you?",
     "move": "the dark figure raises one arm and points straight at Jake, while Jake stumbles one step back in fear"},
    {"image": "Roblox teenager Jake in a black hoodie running back inside his house and locking the front door, scared expression, dark hallway",
     "line": "Jake ran back inside and locked the door. Something was following him.",
     "move": "Jake slams the door shut, locks it and presses his back against the door, breathing hard"},
    {"image": "a glowing smartphone on a bed in a dark Roblox bedroom with a message notification from Mom, Jake in a black hoodie looking at it",
     "line": "Then his phone lit up with a message from Mom: I am upstairs. Do not open the door.",
     "move": "Jake grabs the phone with both hands and stares at the screen, his face turning pale"},
    {"image": "Roblox teenager Jake in a black hoodie at the bottom of the stairs in a dark house, looking up at the dark staircase, shadows",
     "line": "Jake slowly looked toward the staircase. Then... who was standing outside?",
     "move": "Jake takes one slow step up the stairs and looks back over his shoulder at the front door"},
]

ROBLOX_RULE_2 = [
    {"image": "wide shot of a dark Roblox school building at night, fog around the entrance, one classroom window glowing yellow, Mia in a red jacket walking toward the dark school entrance",
     "line": "In this town, {idea}",
     "move": "Mia stops at the school door and looks up as the classroom light flickers and the old school bell above the door swings by itself"},
    {"image": "Roblox girl Mia with long black hair in a red jacket sitting at a desk in a dark classroom at night, looking at her phone, moonlight on the desks",
     "line": "Mia said the rule was a lie. So tonight she stayed late at school to prove it.",
     "move": "Mia lifts her head from her phone and turns to look at the classroom door, worried"},
    {"image": "Roblox girl Mia in a red jacket standing in an empty dark school hallway, closed lockers and classroom doors, flickering ceiling lights",
     "line": "Then the hallway lights went out, one by one.",
     "move": "Mia takes a few slow steps forward down the dark hallway, holding her arms close"},
    {"image": "Roblox girl Mia in a red jacket looking at an old framed class photo on the school hallway wall, dusty frame",
     "line": "On the wall was an old class photo from thirty years ago. One face looked just like her.",
     "move": "Mia leans in close to the old photo and points at one face with a shaking hand"},
    {"image": "a tall dark teacher silhouette standing at the end of a dark Roblox school hallway, pointing, Mia in a red jacket small in the foreground",
     "line": "A teacher stood at the end of the hallway. She smiled and said: You are late.",
     "move": "the teacher raises one hand and waves for Mia to come closer, while Mia steps back"},
    {"image": "Roblox girl Mia in a red jacket pushing hard on a school exit door in a dark hallway, panic on her face",
     "line": "Mia ran for the exit and pushed the door... but it would not open.",
     "move": "Mia pushes both hands against the exit door, then spins around with wide scared eyes"},
    {"image": "the same old framed class photo on the Roblox school wall in daylight, now clearly showing Roblox girl Mia in a red jacket standing with the other classic blocky Roblox students",
     "line": "In the morning, the school was empty. And on the old photo, there was Mia.",
     "move": "in the class photo Mia slowly turns her head and smiles, while the other faces stay still"},
]

ROBLOX_RULE_3 = [
    {"image": "wide shot of a foggy Roblox suburban street at night, blank street sign, glowing street lamps, dark trees, Leo in a blue jacket and brown cap standing with his bike at the corner",
     "line": "In this town, {idea}",
     "move": "Leo stops his bike and turns his head toward the dark side street as fog drifts across the road and the blank street sign creaks in the wind"},
    {"image": "Roblox boy Leo with messy brown hair, blue jacket and brown cap standing with his bike at a dark street corner at night, looking down a narrow side street",
     "line": "Leo never believed the rule. But tonight he took a street that was on no map to test it.",
     "move": "Leo stops his bike completely and stares down the dark side street on his left, hesitating"},
    {"image": "Roblox boy Leo in a blue jacket and brown cap riding his bike fast down a narrow dark street toward a burned old wooden house, moonlight",
     "line": "Something was pulling him toward the old burned house at the end of the road.",
     "move": "Leo pedals faster, leaning forward on the handlebars toward the burned house"},
    {"image": "a burned old Roblox house at the end of a dark street with one warm glowing window, Leo in a blue jacket standing with his bike in front",
     "line": "The old house had burned down years ago. But one window was glowing.",
     "move": "the curtain in the glowing window moves and a small silhouette of a child looks out at Leo"},
    {"image": "Roblox boy Leo in a blue jacket inside a dusty burned room holding a framed family photo, warm lamp light, broken wooden walls",
     "line": "Inside, a family photo hung on the wall. Leo knew every face... except one.",
     "move": "Leo wipes dust from the family photo, then freezes with his mouth open in shock"},
    {"image": "Roblox boy Leo in a blue jacket spinning around with his bike light in the dark street outside the burned house, a small kid in old clothes standing behind him",
     "line": "He turned around slowly. Someone was standing behind him.",
     "move": "Leo spins around with his bike light shaking, the beam lands on a small kid in old clothes"},
    {"image": "close-up of a small Roblox kid in old clothes smiling and waving at Leo in a blue jacket on a dark street, bike light between them",
     "line": "The kid smiled and said: You finally came back, Leo.",
     "move": "the kid slowly raises one hand and waves to Leo, while Leo drops his bike in shock"},
]

ROBLOX_RULE_4 = [
    {"image": "wide shot of a rainy Roblox town street at night, wet road reflecting lights, a colorful glowing ice cream truck parked in the distance, heavy rain, Ava in a yellow raincoat at her bedroom window in the foreground looking out at the truck",
     "line": "In this town, {idea}",
     "move": "Ava leans closer to the window and puts a hand on the glass as rain falls harder and the bright lights of the ice cream truck flicker twice"},
    {     "image": "Roblox girl Ava with short brown hair in a yellow raincoat standing at her bedroom window at night, watching rain, an ice cream bowl on her desk",
     "line": "Ava thought the rule was just a story. But tonight the ice cream truck stopped right outside her house.",
     "move": "Ava picks up the empty ice cream bowl from her desk and looks at it, confused"},
    {"image": "Roblox girl Ava in a yellow raincoat opening the front door of her house at night, rain falling, a bright glowing ice cream truck parked right outside",
     "line": "So one rainy night, she followed the music outside.",
     "move": "Ava steps out into the rain and walks toward the glowing ice cream truck, pulling up her hood"},
    {"image": "a tall ice cream man silhouette inside a glowing Roblox ice cream truck window, stretching out one glowing ice cream cone toward Ava in a yellow raincoat",
     "line": "The truck was open, but the ice cream man had no face.",
     "move": "the ice cream man leans out of the truck window and pushes the glowing cone closer to Ava"},
    {"image": "Roblox kids in old fashioned clothes standing in the rain around a glowing ice cream truck, all holding glowing ice cream cones, Ava in a yellow raincoat watching",
     "line": "Around the truck stood kids in old clothes. They all stopped and turned to her.",
     "move": "the kids slowly turn their heads toward Ava and lift their glowing ice cream cones toward her"},
    {"image": "Roblox girl Ava in a yellow raincoat running back inside her house and locking the door at night, rain outside, dark hallway",
     "line": "Ava ran back to her house and locked the door.",
     "move": "Ava slams the door shut and peeks through the curtain at the empty rainy street"},
    {"image": "a fresh bowl of ice cream on a wooden table in a dark Roblox house with a handwritten note next to it, Ava in a yellow raincoat looking at it",
     "line": "On the table was a fresh bowl, still cold, and a note in her mother's writing: Do not look at them.",
     "move": "Ava picks up the note with shaking hands and reads it, while the front door slowly opens behind her"},
]

ROBLOX_RULE_5 = [
    {"image": "wide shot of a dark Roblox town square at night with a tall old clock tower, big full moon, glowing clock face, Sam in a green hoodie standing at his bedroom window in the foreground looking out at the tower",
     "line": "In this town, {idea}",
     "move": "Sam pulls back his curtain and leans toward the window as the huge clock hands on the tower move backwards and the big bell starts to swing"},
    {"image": "Roblox boy Sam with messy black hair in a green hoodie standing at his bedroom window at night, looking out at a glowing clock tower in the distance",
     "line": "Sam never believed the rule. But tonight the tower bell rang after midnight.",
     "move": "Sam pulls back his curtain and leans toward the window, staring at the glowing clock face"},
    {"image": "Roblox boy Sam in a green hoodie climbing old stone spiral stairs inside a dark clock tower with a flashlight, cobwebs on the walls",
     "line": "At ten past midnight, he climbed the tower stairs to see why.",
     "move": "Sam climbs the last steps and pushes open the heavy wooden door at the top of the tower"},
    {"image": "top room of a Roblox clock tower with giant brass gears, a small old Roblox clock keeper avatar in a long coat standing with his back turned, Roblox boy Sam in a green hoodie with flashlight",
     "line": "At the top, a small old clock keeper was turning the giant gears.",
     "move": "the old clock keeper slowly turns his head around to look at Sam, his eyes glowing pale blue"},
    {"image": "the small old Roblox clock keeper avatar pointing up at the huge glowing clock face inside the Roblox clock tower, Roblox boy Sam in a green hoodie watching with his flashlight lowered",
     "line": "He pointed at the clock. It was about to strike thirteen.",
     "move": "the clock keeper raises a shaking finger toward the huge clock face as the hands reach thirteen"},
    {"image": "Roblox boy Sam in a green hoodie running down the dark spiral tower stairs with his hands over his ears, looking back up toward the light",
     "line": "The tower bell rang once. Thirteen times. And Sam ran.",
     "move": "Sam sprints down the spiral stairs, stumbling, and glances back up toward the top of the tower"},
    {"image": "Roblox boy Sam in a green hoodie in his bedroom in the morning holding a rusty old tower key, sunlight through the window, clock on the wall showing twelve",
     "line": "In the morning, the clock stood at twelve. But on Sam's desk was an old tower key, carved with one name: Sam.",
     "move": "Sam picks up the rusty tower key and the carved name glows softly in his hand"},
]

# --------------------------------------------------------------------------
# Football (real humans) stories
# --------------------------------------------------------------------------

SOCCER_1 = [
    {"image": "wide shot of a huge modern football stadium at night, packed crowd, bright floodlights, green pitch, real human fans in the stands",
     "line": "{Idea} Everyone has an opinion.",
     "move": "the crowd jumps up waving scarves and the players run out of the tunnel onto the pitch"},
    {"image": "Leo, a real human football star, 26 years old, short dark hair, wearing a red jersey, standing in the stadium tunnel before a big match, confident smile",
     "line": "Meet Leo. Red jersey. He scores in every big match. He says the answer is easy: him.",
     "move": "Leo walks forward out of the tunnel, smiles and taps his chest with one hand"},
    {"image": "Marco, a real human football star, 29 years old, short blond hair, wearing a blue jersey, arms crossed in the mixed zone of a stadium",
     "line": "Then there is Marco. Blue jersey. He says Leo is not even close.",
     "move": "Marco uncrosses his arms, leans toward the camera and shakes his head with a smirk"},
    {"image": "Leo in the red jersey and Marco in the blue jersey facing each other in a bright press room, microphones on the table, both talking and pointing at each other",
     "line": "Before the Champions League final, they met in the press room. Microphones on. Cameras rolling.",
     "move": "both lean over the table and point at each other, the microphones shaking"},
    {"image": "Marco in the blue jersey pointing at a big screen with football match statistics in a press room, Leo in the red jersey laughing",
     "line": "Marco showed the numbers. Leo just laughed and showed his trophy shelf.",
     "move": "Marco slams his hand on the table and points at the stats screen while Leo throws his head back laughing"},
    {"image": "a real human football coach in a dark suit standing between Leo in the red jersey and Marco in the blue jersey in a press room, holding up a golden football trophy",
     "line": "Then the coach walked in with the trophy and said one thing: settle it on the pitch.",
     "move": "the coach steps between them and lifts the golden trophy high above his head"},
    {"image": "Leo in the red jersey and Marco in the blue jersey kicking the ball on the pitch during a Champions League style night match in a packed stadium, floodlights",
     "line": "So on Saturday, only one of them can be right. Who is your pick? Tell us in the comments.",
     "move": "Leo kicks the ball forward and Marco slides in to block it as camera flashes fill the stadium"},
]

SOCCER_2 = [
    {"image": "wide shot of a cozy football cafe at night, real human fans cheering at tables, big TV screen showing a night football match, warm lights",
     "line": "{Idea} In this cafe, everyone has an answer.",
     "move": "the fans raise their arms and the TV screen flashes with a goal replay"},
    {"image": "Leo, a real human football fan, 28 years old, short dark hair, wearing a red jersey, sitting at a table with a laptop showing football stats, pointing at the screen",
     "line": "Leo has watched every match this season. He says the answer is very clear.",
     "move": "Leo slams the table and points at the laptop screen with a serious face"},
    {"image": "Marco, a real human football fan, 30 years old, short blond hair, wearing a blue jersey, sitting across the table with arms crossed, smirking",
     "line": "Marco pulled up a chair. He says Leo only watches highlights.",
     "move": "Marco leans back, crosses his arms tighter and shakes his head with a smirk"},
    {"image": "real human Leo in a red jersey and Marco in a blue jersey leaning across a cafe table arguing, holding up their phones side by side, other fans watching",
     "line": "Then they put their phones side by side. Both screens said the stats were on their side.",
     "move": "both stand up slightly, lean across the table and jab fingers at each other's phones"},
    {"image": "a real human cafe owner in a white apron standing between Leo in red and Marco in blue, holding an old football under one arm, smiling",
     "line": "The cafe owner put an old football on the table and said only one thing: play.",
     "move": "the cafe owner sets the football down on the table and points toward the door"},
    {"image": "Leo in a red jersey and Marco in a blue jersey playing football on a small outdoor pitch at night under one floodlight, real humans, determined faces",
     "line": "So they played. Under one light. Winner pays for the coffee.",
     "move": "Leo dribbles and shoots while Marco stretches his leg to block the ball"},
    {"image": "real human Leo in a red jersey and Marco in a blue jersey sitting back at the cafe table, tired and laughing, the football between them",
     "line": "After the final whistle, they still argued. So who is right? Tell us in the comments.",
     "move": "both reach out and shake hands, then look at the camera and point at each other"},
]

SOCCER_3 = [
    {"image": "wide shot from inside a dark stadium tunnel looking out at a bright packed football pitch at night, floodlights at the end of the tunnel",
     "line": "{Idea} Before kickoff, the tunnel was silent.",
     "move": "the camera pushes slowly forward toward the bright pitch as shadows move ahead"},
    {"image": "Leo, a real human football striker, 25 years old, short dark hair, red jersey, sitting on a bench in the stadium tunnel tying his boots, focused face",
     "line": "Leo is a striker. He says no keeper in the world can stop him.",
     "move": "Leo pulls his boots tight, stands up and looks ahead with a determined face"},
    {"image": "Marco, a real human goalkeeper, 29 years old, short blond hair, black and blue keeper kit, big gloves, standing in the stadium tunnel, punching his glove",
     "line": "Marco is the goalkeeper. He keeps a list of strikers he has stopped.",
     "move": "Marco stretches both arms out wide and punches his fist into his glove"},
    {"image": "real human Leo in a red jersey and Marco the goalkeeper in a black and blue kit facing each other in the stadium tunnel, close up, tense stares",
     "line": "They met under the stadium tunnel. Only one of them walked out smiling.",
     "move": "both step closer to each other, chests out, glaring face to face"},
    {"image": "a real human referee in a black kit standing between Leo in red and Marco the goalkeeper in the tunnel, holding a football up in one hand",
     "line": "The referee held up the ball and said: prove it.",
     "move": "the referee holds the ball out between them and both players look down at it"},
    {"image": "Leo in a red jersey striking the ball hard in a packed night stadium while Marco the goalkeeper dives full stretch toward the corner, real humans",
     "line": "One shot. One save. The whole stadium stood up.",
     "move": "Leo hits the shot and Marco dives across the goal, fingers stretched toward the ball, crowd rising"},
    {"image": "real human Leo in a red jersey and Marco the goalkeeper in a black and blue kit shaking hands on the pitch after the match, tired smiles, stadium lights behind",
     "line": "Who wins this debate? You decide. Tell us in the comments.",
     "move": "they shake hands and point at each other, laughing, while the stadium lights shine behind"},
]

SOCCER_4 = [
    {"image": "wide shot of a modern TV football studio at night, big screens showing match highlights, bright studio lights, empty desk, real human crew in the background",
     "line": "{Idea} Tonight, two experts disagree completely.",
     "move": "the big screens flash match highlights and the studio lights brighten"},
    {"image": "Leo, a real human ex-footballer pundit, 40 years old, dark hair, grey suit and red tie, sitting in a TV studio chair, gesturing strongly at the camera",
     "line": "Leo, the ex-striker, says the answer is obvious and everyone else is wrong.",
     "move": "Leo leans forward in his chair and waves one finger at the camera"},
    {"image": "Marco, a real human ex-footballer pundit, 42 years old, short blond hair, navy suit and blue tie, sitting in a TV studio holding a tablet, calm smile",
     "line": "Marco, the ex-defender, brought one tablet full of numbers.",
     "move": "Marco holds up the tablet and taps the screen with a pen, smiling calmly"},
    {"image": "real human Leo in a grey suit and red tie and Marco in a navy suit and blue tie sitting across a TV studio desk arguing, pointing at each other, cameras in front",
     "line": "The host asked one simple question. Both answered at the same time.",
     "move": "both lean across the desk and point at the big screen behind them at the same time"},
    {"image": "a real human TV host in a dark suit standing in front of a big studio screen showing football statistics, raising both hands for calm, Leo and Marco behind him",
     "line": "The numbers said Marco was right. The highlights said Leo was right.",
     "move": "the host steps in front of the screen and holds both hands up while Leo and Marco keep arguing behind him"},
    {"image": "real human Leo in a grey suit and Marco in a navy suit pulling a golden football boot trophy across the studio desk toward themselves, host watching amused",
     "line": "So the host gave them until Saturday. The pitch would decide.",
     "move": "both grip the golden boot trophy and pull it across the desk toward themselves"},
    {"image": "real human Leo in a grey suit and Marco in a navy suit laughing and sitting back in their TV studio chairs at the end of the show, warm studio lights",
     "line": "The loudest voice does not win matches. Who is your pick? Tell us in the comments.",
     "move": "both nod, point at the camera and sit back in their chairs smiling"},
]

# --------------------------------------------------------------------------
# Trending news (real humans) stories
# --------------------------------------------------------------------------

TRENDING_1 = [
    {"image": "Maya, a 33-year-old real human female news reporter with dark hair, wearing a yellow blazer, standing in a modern TV news studio with big screens behind her",
     "line": "Everyone is talking about this today: {idea}",
     "move": "Maya turns slightly toward the camera, raises her eyebrows and lifts one hand as she speaks"},
    {"image": "Maya, a real human female news reporter with dark hair in a yellow blazer, holding a microphone and reporting live on a busy city street, real people walking past",
     "line": "It is one of the top stories on Google News today, and people everywhere are sharing it.",
     "move": "Maya walks one step forward with the microphone while people pass behind her and one man glances back"},
    {"image": "a real human man and woman sitting on a couch in a living room watching a news report on a TV, disagreeing with each other",
     "line": "Some people love the news. Others are not so sure.",
     "move": "the man shrugs with open hands while the woman shakes her head and turns to face him"},
    {"image": "close-up of real human hands holding a smartphone showing a news feed with comments, blurred city street behind",
     "line": "On social media, the debate is already big.",
     "move": "the thumb scrolls down the feed and tilts the phone, new comments popping up on the screen"},
    {"image": "Maya, a real human female news reporter with dark hair in a yellow blazer, standing in a busy TV newsroom with other real human reporters working at monitors",
     "line": "Reporters are still checking the facts, so more details may come soon.",
     "move": "Maya steps toward a desk and points at a monitor where another reporter is typing fast"},
    {"image": "a crowd of real human people talking on a city street in the daytime, one man in front holding a newspaper and reading it",
     "line": "One thing is clear: everyone will be watching what happens next.",
     "move": "the man lowers his newspaper and looks straight at the camera while people behind him turn their heads"},
    {"image": "Maya, a real human female news reporter with dark hair in a yellow blazer, smiling at the camera in the TV news studio",
     "line": "What do you think about this story? Tell us in the comments, and follow for more daily news.",
     "move": "Maya smiles wider, folds her hands on the desk and nods at the camera"},
]

TRENDING_2 = [
    {"image": "Tom, a 35-year-old real human male news reporter with short brown hair and glasses, wearing a navy suit and holding a microphone, standing in front of a big city hall building in daylight",
     "line": "Everyone is talking about this today: {idea}",
     "move": "Tom turns to the camera and lifts his microphone, wind moving his hair slightly"},
    {"image": "Tom, a real human male news reporter in a navy suit with glasses, walking through a busy city street holding a microphone, real human people around looking at phones",
     "line": "It is one of the top stories on Google News today, and people everywhere are sharing it.",
     "move": "Tom walks forward through the crowd while a woman beside him looks up from her phone"},
    {"image": "two real human friends sitting at a small cafe table in the daytime, one holding a phone showing news, both talking and disagreeing",
     "line": "Some people love the news. Others are not so sure.",
     "move": "one friend leans back and laughs while the other puts the phone down and shakes his head"},
    {"image": "close-up of a real human hand holding a smartphone showing a news article and comment section, cafe table and coffee cup blurred behind",
     "line": "On social media, the debate is already big.",
     "move": "the thumb types a reply on the phone and taps send, then scrolls through new comments"},
    {"image": "Tom, a real human male news reporter in a navy suit with glasses, standing in a busy TV newsroom pointing at a big monitor with other reporters working behind him",
     "line": "Reporters are still checking the facts, so more details may come soon.",
     "move": "Tom steps closer to the big monitor and points at it while a colleague turns in her chair"},
    {"image": "a real human family sitting at a small dinner table in a living room watching a TV news report, plates on the table, evening light",
     "line": "One thing is clear: everyone will be watching what happens next.",
     "move": "the whole family turns their heads toward the TV at the same time, forks frozen in the air"},
    {"image": "Tom, a real human male news reporter in a navy suit with glasses, smiling at the camera in front of the city hall building, holding his microphone down",
     "line": "What do you think about this story? Tell us in the comments, and follow for more daily news.",
     "move": "Tom smiles, nods and gestures toward the camera with his free hand"},
]

TRENDING_3 = [
    {"image": "Priya, a 29-year-old real human female news reporter with curly dark hair, wearing a red blazer, standing in a modern news studio next to a big wall screen with a world map",
     "line": "Everyone is talking about this today: {idea}",
     "move": "Priya turns toward the big screen behind her and points at it, then looks back at the camera"},
    {"image": "Priya, a real human female news reporter with curly dark hair in a red blazer, standing in front of a large touch screen showing breaking news graphics, touching the screen",
     "line": "It is one of the top stories on Google News today, and people everywhere are sharing it.",
     "move": "Priya swipes across the big touch screen and taps a point on the news graphic"},
    {"image": "real human people sitting inside a subway train, one woman and one man looking at their phones and showing the screen to each other",
     "line": "Some people love the news. Others are not so sure.",
     "move": "the woman nods and shows her phone to the man, while the man shakes his head and leans back"},
    {"image": "a real human female reporter holding a microphone on a city sidewalk, interviewing a real human woman who is talking and pointing at her phone",
     "line": "On social media, the debate is already big.",
     "move": "the woman being interviewed looks into the microphone and lifts her phone toward the camera"},
    {"image": "Priya, a real human female news reporter in a red blazer, walking through a busy newsroom at night with reporters at desks and glowing monitors",
     "line": "Reporters are still checking the facts, so more details may come soon.",
     "move": "Priya walks between the desks and stops as a reporter turns around to show her a screen"},
    {"image": "two real human friends sitting on a couch at home looking at one smartphone together, one laughing and one surprised, lamp light, evening",
     "line": "One thing is clear: everyone will be watching what happens next.",
     "move": "one friend shows the phone to the other; both lean in and point at the screen together"},
    {"image": "Priya, a real human female news reporter with curly dark hair in a red blazer, smiling at the camera in the modern news studio with the big screen glowing behind her",
     "line": "What do you think about this story? Tell us in the comments, and follow for more daily news.",
     "move": "Priya smiles, points at the camera with one hand and nods as the screen behind her changes"},
]

# --------------------------------------------------------------------------
# Football match stories: top 5 European leagues with famous players
# Prematch -> star entrance -> rival -> match action -> goal -> crazy team
# celebration -> question to the comments. Real humans, moving in every scene.
# --------------------------------------------------------------------------

SOCCER_PREMIER = [
    {"image": "wide shot of a packed Premier League football stadium at night, real human fans singing with red and sky blue scarves, bright floodlights, green pitch, big screens",
     "line": "{Idea} Matchday in the Premier League.",
     "move": "the crowd jumps up waving red and sky blue scarves while both teams walk out of the tunnel onto the pitch"},
    {"image": "Erling Haaland, a real human football star with long blond hair tied back, wearing a sky blue jersey number 9, standing in a dark stadium tunnel before a night match, focused face, floodlights behind him",
     "line": "Erling Haaland steps out of the tunnel. The whole stadium gets louder.",
     "move": "Haaland walks forward into the light, claps his hands once and points at the crowd"},
    {"image": "Mohamed Salah, a real human football star with curly dark hair and a beard, wearing a red jersey number 11, standing in the stadium tunnel with arms crossed, confident smile",
     "line": "On the other side is Mohamed Salah. He says today is his day.",
     "move": "Salah uncrosses his arms, smiles and taps the badge on his red shirt"},
    {"image": "Erling Haaland in a sky blue jersey dribbling a football past two defenders in a packed night stadium, Mohamed Salah in a red jersey chasing behind, real humans, floodlights",
     "line": "Kickoff! Haaland takes the ball and runs straight at the red defense.",
     "move": "Haaland knocks the ball past a defender and sprints toward the goal while Salah chases behind him"},
    {"image": "Erling Haaland in a sky blue jersey striking a football into the top corner of the goal, goalkeeper diving too late, packed Premier League stadium at night, net moving",
     "line": "He shoots! Top corner! The net rips and the stadium explodes!",
     "move": "the ball hits the top corner of the net, the goalkeeper lands on the grass and Haaland starts to run with arms wide"},
    {"image": "Erling Haaland in a sky blue jersey sliding on his knees celebrating a goal, four teammates in sky blue jumping on him, crazy Premier League crowd, fireworks and camera flashes",
     "line": "He slides on his knees and the whole team jumps on him!",
     "move": "Haaland screams with joy with arms spread wide while teammates jump on his back and the crowd goes crazy"},
    {"image": "Erling Haaland in a sky blue jersey standing in front of a roaring Premier League crowd with both arms raised, Mohamed Salah in a red jersey clapping in the background, real humans",
     "line": "Who is the real king of the Premier League? Tell us in the comments.",
     "move": "Haaland raises both arms to the crowd and Salah nods at him from the background"},
]

SOCCER_LALIGA = [
    {"image": "wide shot of a huge La Liga football stadium at night, real human fans with white and blue-red flags, bright floodlights, green pitch, big screens",
     "line": "{Idea} Matchday in La Liga.",
     "move": "the crowd rises and waves white and blue-red flags as the players walk out of the tunnel"},
    {"image": "Kylian Mbappe, a real human football star with short dark hair, wearing a white jersey number 9, standing in a dark stadium tunnel before a night match, focused face, floodlights behind",
     "line": "Kylian Mbappe walks out of the tunnel. The crowd is already on its feet.",
     "move": "Mbappe claps his hands twice and walks forward into the light with a serious face"},
    {"image": "Lamine Yamal, a young real human football star with short curly dark hair, wearing a blue and red striped jersey number 10, standing in the stadium tunnel, confident smile",
     "line": "Then there is Lamine Yamal. The young star says this is his night.",
     "move": "Yamal smiles, taps the badge on his chest and points one finger up to the sky"},
    {"image": "Kylian Mbappe in a white jersey dribbling a football at speed in a packed night stadium, Lamine Yamal in a blue and red striped jersey chasing behind, real humans",
     "line": "Kickoff! Mbappe gets the ball and goes straight for the goal.",
     "move": "Mbappe flicks the ball through a defender's legs and accelerates toward the goal while Yamal chases"},
    {"image": "Kylian Mbappe in a white jersey bending a shot into the top corner of the goal, goalkeeper stretched too late, packed La Liga stadium at night",
     "line": "He curls it! Top corner! The whole stadium jumps at once!",
     "move": "the ball curls into the top corner of the net, the goalkeeper lands on the grass and Mbappe runs away with arms wide"},
    {"image": "Kylian Mbappe in a white jersey sliding on his knees in celebration as four teammates in white pile on him, crazy La Liga crowd, camera flashes",
     "line": "He slides on his knees and his teammates pile on top of him!",
     "move": "Mbappe screams with joy with arms spread wide while his teammates jump on him and the crowd goes wild"},
    {"image": "Kylian Mbappe in a white jersey standing with both arms raised in front of a roaring La Liga crowd, Lamine Yamal in a blue and red striped jersey clapping in the background",
     "line": "Who is the king of La Liga? Mbappe or Yamal? Tell us in the comments.",
     "move": "Mbappe raises both arms to the crowd and Yamal applauds him from the background"},
]

SOCCER_SERIEA = [
    {"image": "wide shot of a huge Italian Serie A football stadium at night, real human fans with blue-black and red-black flags, bright floodlights, green pitch, big screens",
     "line": "{Idea} Matchday in Serie A.",
     "move": "the crowd sings and waves blue-black and red-black flags as both teams walk onto the pitch"},
    {"image": "Lautaro Martinez, a real human football star with short dark hair and a beard, wearing a blue and black striped jersey number 10, standing in a dark stadium tunnel, intense face",
     "line": "Lautaro Martinez leads the blue and black team out of the tunnel.",
     "move": "Lautaro claps his hands hard, shouts something and marches forward into the light"},
    {"image": "Rafael Leao, a real human football star with short dark hair, wearing a red and black striped jersey number 10, standing in the stadium tunnel, confident smile",
     "line": "Across the tunnel is Rafael Leao. He smiles and says the city is his.",
     "move": "Leao smiles, taps his chest badge and spreads his arms wide toward the crowd"},
    {"image": "Lautaro Martinez in blue and black stripes dribbling a football past a defender in a packed night stadium, Rafael Leao in red and black stripes chasing behind, real humans",
     "line": "Kickoff! Lautaro takes the ball and cuts through the red and black defense.",
     "move": "Lautaro feints past a defender and sprints toward the goal while Leao chases behind"},
    {"image": "Lautaro Martinez in blue and black stripes smashing a shot into the bottom corner of the goal, goalkeeper diving too late, packed Serie A stadium at night",
     "line": "He shoots! Bottom corner! The net shakes and the stadium erupts!",
     "move": "the ball hits the bottom corner of the net and Lautaro turns and runs toward the fans with arms wide"},
    {"image": "Lautaro Martinez in blue and black stripes sliding on his knees in celebration as teammates pile on him, crazy Serie A crowd, fireworks",
     "line": "He slides on his knees and the whole team jumps on him!",
     "move": "Lautaro screams with joy, arms out wide, while teammates pile onto his back and the fans go crazy"},
    {"image": "Lautaro Martinez in blue and black stripes standing with both arms raised in front of a roaring Serie A crowd, Rafael Leao in red and black stripes clapping behind him",
     "line": "Who rules Serie A? Lautaro or Leao? Tell us in the comments.",
     "move": "Lautaro pumps both fists to the crowd while Leao claps him from behind"},
]

SOCCER_BUNDESLIGA = [
    {"image": "wide shot of a huge German Bundesliga football stadium at night, real human fans, a giant yellow wall of fans, red and yellow flags, floodlights, green pitch",
     "line": "{Idea} Matchday in the Bundesliga.",
     "move": "the yellow wall of fans jumps together and waves red and yellow flags as the teams walk out"},
    {"image": "Harry Kane, a real human football star with short light brown hair and a beard, wearing a red jersey number 9, standing in a dark stadium tunnel, focused face",
     "line": "Harry Kane walks out of the tunnel with the captain armband on.",
     "move": "Kane adjusts his armband, claps once and marches forward into the light"},
    {"image": "Serhou Guirassy, a real human football star with short dark hair, wearing a yellow and black jersey number 9, standing in the stadium tunnel, intense face",
     "line": "In yellow and black is Serhou Guirassy. He wants the same trophy.",
     "move": "Guirassy raises one fist, stares ahead and walks toward the pitch"},
    {"image": "Harry Kane in a red jersey dribbling a football toward the penalty area in a packed night stadium, Serhou Guirassy in yellow and black chasing behind, real humans",
     "line": "Kickoff! Kane gets the ball and drives at the yellow and black defense.",
     "move": "Kane shifts the ball onto his right foot and curls a shot toward the top corner while Guirassy slides in behind"},
    {"image": "Harry Kane in a red jersey curling a shot into the top corner of the goal, goalkeeper flying too late, packed Bundesliga stadium at night",
     "line": "He curls it! Top corner! The net moves and the stadium explodes!",
     "move": "the ball bends into the top corner, the goalkeeper lands on the grass and Kane starts running with arms wide"},
    {"image": "Harry Kane in a red jersey sliding on his knees in celebration as teammates in red pile on him, crazy Bundesliga crowd, camera flashes",
     "line": "He slides on his knees and his teammates jump on him!",
     "move": "Kane screams with joy with arms spread wide while teammates pile on his back and the crowd goes wild"},
    {"image": "Harry Kane in a red jersey standing with both arms raised in front of the yellow wall of fans, Serhou Guirassy in yellow and black clapping in the background",
     "line": "Kane or Guirassy: who is the best striker in Germany? Tell us in the comments.",
     "move": "Kane lifts both arms to the yellow wall and Guirassy claps him from behind"},
]

SOCCER_LIGUE1 = [
    {"image": "wide shot of a huge French Ligue 1 football stadium at night, real human fans with navy blue and white flags, bright floodlights, green pitch, big screens",
     "line": "{Idea} Matchday in Ligue 1.",
     "move": "the crowd jumps and waves navy blue and white flags as both teams walk out of the tunnel"},
    {"image": "Ousmane Dembele, a real human football star with short dark hair, wearing a navy blue jersey with a red stripe number 10, standing in a dark stadium tunnel, focused face",
     "line": "Ousmane Dembele walks out first. He says France belongs to Paris.",
     "move": "Dembele claps his hands, smiles and walks forward into the light"},
    {"image": "Mason Greenwood, a real human football star with short dark hair and a trimmed beard, wearing a white jersey with light blue trim number 10, standing in the stadium tunnel, calm face",
     "line": "In white is Mason Greenwood. He says tonight the south comes to Paris.",
     "move": "Greenwood lifts his chin, taps the badge on his white shirt and walks toward the pitch"},
    {"image": "Ousmane Dembele in a navy blue jersey dribbling a football past two defenders in a packed night stadium, Mason Greenwood in a white jersey chasing behind, real humans",
     "line": "Kickoff! Dembele takes the ball and runs straight at the white defense.",
     "move": "Dembele flicks the ball past a defender and bursts forward while Greenwood chases behind him"},
    {"image": "Ousmane Dembele in a navy blue jersey striking a shot into the top corner of the goal, goalkeeper stretched too late, packed Ligue 1 stadium at night",
     "line": "He shoots! Top corner! The net rips and the stadium erupts!",
     "move": "the ball hits the top corner of the net and Dembele runs away with both arms wide"},
    {"image": "Ousmane Dembele in a navy blue jersey sliding on his knees in celebration as four teammates in navy blue pile on him, crazy Ligue 1 crowd, fireworks",
     "line": "He slides on his knees and the whole team jumps on him!",
     "move": "Dembele screams with joy with arms spread wide while his teammates pile on him and the crowd goes crazy"},
    {"image": "Ousmane Dembele in a navy blue jersey standing with both arms raised in front of a roaring Ligue 1 crowd, Mason Greenwood in a white jersey clapping in the background",
     "line": "Dembele or Greenwood: who is the king of France? Tell us in the comments.",
     "move": "Dembele pumps both arms to the crowd while Greenwood nods and claps behind him"},
]

# --------------------------------------------------------------------------
# Post-match stories: a big team loses, dressing room reacts, revenge next.
# Rotates the top 5 leagues and big clubs with real star players.
# --------------------------------------------------------------------------

SOCCER_POST_MANCITY = [
    {     "image": "wide shot of a packed Premier League stadium at night after the final whistle, Manchester City players in sky blue kits on their knees on the pitch, opposing fans celebrating wildly in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the opposing fans jump and scream in the stands while the sky blue players drop their heads on the grass"},
    {"image": "Erling Haaland, a real human football star with long blond hair tied back, wearing a sky blue jersey number 9, sitting alone on a bench in the dressing room with his head down, sweat on his face, boots on, Rodri, a real human football star with short dark hair and a beard, wearing a sky blue jersey number 16, sitting beside him with his head down",
     "line": "Erling Haaland sat alone on the bench. Rodri sat next to him and said nothing.",
     "move": "Haaland buries his face in his hands, then lifts his head and stares ahead with angry eyes while Rodri shakes his head slowly"},
    {"image": "Phil Foden, a real human football star with short light brown hair, wearing a sky blue jersey number 47, slamming his fist against a metal locker in the dressing room, angry face, Bernardo Silva, a real human football star with long dark curly hair, wearing a sky blue jersey number 20, kicking a water bottle across the room",
     "line": "Phil Foden slammed his fist against the locker. Bernardo Silva kicked a bottle across the room.",
     "move": "Foden punches the locker door again while Bernardo kicks the bottle and points at the badge on his sky blue shirt"},
    {"image": "a real human football coach in a dark suit and sky blue tie at a press conference table with microphones and camera flashes, angry face, pointing forward, Erling Haaland in a sky blue jersey sitting beside him with a hard face",
     "line": "In the press room, the coach said one thing: this is not how champions answer. Haaland sat beside him and nodded.",
     "move": "the coach leans on the table and points at the reporters while Haaland leans forward and nods hard"},
    {"image": "Erling Haaland and Bernardo Silva in sky blue jerseys sitting on the grass of the empty night pitch of a huge dark stadium, looking up at the floodlights, a football beside them",
     "line": "Later that night, Haaland and Bernardo stayed behind on the empty pitch.",
     "move": "Haaland clenches both fists and looks up at the stadium lights while Bernardo nods slowly with a hard face"},
    {"image": "Manchester City players Phil Foden, Rodri, Ruben Dias and Jeremy Doku in sky blue kits standing in a tight circle in the dressing room with arms around each other, the coach in the middle, fired up",
     "line": "Then Foden, Rodri, Dias and Doku stood up. Next match, we answer on the pitch.",
     "move": "the whole team tightens the circle, raises their fists together and shouts"},
    {"image": "Erling Haaland in a sky blue jersey smashing a football into the top corner of the net in a packed night stadium, goalkeeper beaten, teammates Phil Foden and Jeremy Doku in sky blue sprinting toward him",
     "line": "And in the next match, Haaland fired one into the top corner. Foden and Doku sprinted to him. Revenge is coming.",
     "move": "Haaland screams at the crowd with arms wide while Foden and Doku jump on him"},
]

SOCCER_POST_REAL = [
    {     "image": "wide shot of a packed La Liga stadium at night after the final whistle, Real Madrid players in white kits on their knees on the pitch, opposing fans celebrating wildly in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the opposing fans jump and scream in the stands while the white shirts drop their heads on the grass"},
    {"image": "Kylian Mbappe, a real human football star with short dark hair, wearing a white jersey number 9, sitting alone on a bench in the dressing room with his head down, sweat on his face, boots on, Vinicius Junior, a real human football star with short dark curly hair, wearing a white jersey number 7, sitting beside him with a towel over his head",
     "line": "Kylian Mbappe sat alone on the bench. Vinicius Junior sat next to him with a towel over his head.",
     "move": "Mbappe buries his face in his hands then lifts his head while Vinicius pulls the towel off and stares ahead"},
    {"image": "Jude Bellingham, a real human football star with short dark hair, wearing a white jersey number 5, slamming his fist against a metal locker in the dressing room, angry face, Rodrygo, a real human football star with short dark hair, wearing a white jersey number 11, sitting on a bench with his boots off, head down",
     "line": "Jude Bellingham slammed his fist against the locker. Rodrygo sat in silence with his boots off.",
     "move": "Bellingham punches the locker door again while Rodrygo drops his boots and looks up"},
    {"image": "a real human football coach in a dark suit at a press conference table with microphones and camera flashes, angry face, pointing forward, Kylian Mbappe in a white jersey sitting beside him with a hard face",
     "line": "In the press room, the coach said one thing: this is not how champions answer. Mbappe sat beside him and nodded.",
     "move": "the coach leans on the table and points at the reporters while Mbappe leans forward and nods hard"},
    {"image": "Kylian Mbappe, a real human football star with short dark hair wearing a white jersey number 9, and Federico Valverde, a real human football star with short light brown hair and a beard wearing a white jersey number 15, sitting on the grass of the empty night pitch of a huge dark stadium, looking up at the floodlights, a football beside them",
     "line": "Later that night, Mbappe and Valverde stayed behind on the empty pitch.",
     "move": "Mbappe clenches both fists and looks up at the stadium lights while Valverde nods slowly with a hard face"},
    {"image": "Real Madrid players Kylian Mbappe, Jude Bellingham, Vinicius Junior, Rodrygo and Federico Valverde in white kits standing in a tight circle in the dressing room with arms around each other, the coach in the middle, fired up",
     "line": "Then Mbappe, Bellingham, Vinicius and Valverde stood up. Next match, we answer on the pitch.",
     "move": "the whole team tightens the circle, raises their fists together and shouts"},
    {"image": "Kylian Mbappe in a white jersey smashing a football into the top corner of the net in a packed night stadium, goalkeeper beaten, teammates Vinicius Junior and Jude Bellingham in white sprinting toward him",
     "line": "And in the next match, Mbappe fired one into the top corner. Vinicius and Bellingham sprinted to him. Revenge is coming.",
     "move": "Mbappe screams at the crowd with arms wide while Vinicius and Bellingham jump on him"},
]

SOCCER_POST_INTER = [
    {     "image": "wide shot of a packed Serie A stadium at night after the final whistle, Inter Milan players in blue and black striped kits on their knees on the pitch, opposing fans celebrating in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the opposing fans jump and scream in the stands while the blue and black players drop their heads on the grass"},
    {"image": "Lautaro Martinez, a real human football star with short dark hair and a beard, wearing a blue and black striped jersey number 10, sitting alone on a bench in the dressing room with his head down, sweat on his face, Marcus Thuram, a real human football star with short dark hair, wearing a blue and black striped jersey number 9, sitting beside him with his head down",
     "line": "Lautaro Martinez sat alone on the bench. Marcus Thuram sat next to him and said nothing.",
     "move": "Lautaro buries his face in his hands then lifts his head while Thuram shakes his head slowly"},
    {"image": "Nicolo Barella, a real human football star with short dark hair, wearing a blue and black striped jersey number 23, slamming his fist against a metal locker in the dressing room, angry face, Federico Dimarco, a real human football star with short dark hair, wearing a blue and black striped jersey number 32, sitting on a bench with a towel over his head",
     "line": "Nicolo Barella slammed his fist against the locker. Federico Dimarco sat in silence.",
     "move": "Barella punches the locker door again while Dimarco pulls the towel off and looks up"},
    {"image": "a real human football coach in a dark suit at a press conference table with microphones and camera flashes, angry face, pointing forward, Lautaro Martinez in a blue and black striped jersey sitting beside him with a hard face",
     "line": "In the press room, the coach said one thing: this is not how champions answer. Lautaro sat beside him and nodded.",
     "move": "the coach leans on the table and points at the reporters while Lautaro leans forward and nods hard"},
    {"image": "Lautaro Martinez and Alessandro Bastoni in blue and black striped jerseys sitting on the grass of the empty night pitch of a huge dark stadium, looking up at the floodlights, a football beside them",
     "line": "Later that night, Lautaro and Bastoni stayed behind on the empty pitch.",
     "move": "Lautaro clenches both fists and looks up at the stadium lights while Bastoni nods slowly with a hard face"},
    {"image": "Inter Milan players Lautaro Martinez, Nicolo Barella, Marcus Thuram, Federico Dimarco and Alessandro Bastoni in blue and black striped kits standing in a tight circle in the dressing room with arms around each other, the coach in the middle, fired up",
     "line": "Then Lautaro, Barella, Thuram and Dimarco stood up. Next match, we answer on the pitch.",
     "move": "the whole team tightens the circle, raises their fists together and shouts"},
    {"image": "Lautaro Martinez in a blue and black striped jersey smashing a football into the top corner of the net in a packed night stadium, goalkeeper beaten, teammates Marcus Thuram and Nicolo Barella sprinting toward him",
     "line": "And in the next match, Lautaro fired one into the top corner. Thuram and Barella sprinted to him. Revenge is coming.",
     "move": "Lautaro screams at the crowd with arms wide while Thuram and Barella jump on him"},
]

SOCCER_POST_BAYERN = [
    {     "image": "wide shot of a packed Bundesliga stadium at night after the final whistle, Bayern Munich players in red kits on their knees on the pitch, opposing fans celebrating in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the opposing fans jump and scream in the stands while the red shirts drop their heads on the grass"},
    {"image": "Harry Kane, a real human football star with short light brown hair and a beard, wearing a red jersey number 9, sitting alone on a bench in the dressing room with his head down, sweat on his face, Joshua Kimmich, a real human football star with short light brown hair, wearing a red jersey number 6, sitting beside him with his head down",
     "line": "Harry Kane sat alone on the bench. Joshua Kimmich sat next to him and said nothing.",
     "move": "Kane buries his face in his hands then lifts his head while Kimmich shakes his head slowly"},
    {"image": "Jamal Musiala, a real human football star with short dark curly hair, wearing a red jersey number 42, slamming his fist against a metal locker in the dressing room, angry face, Michael Olise, a real human football star with short dark hair, wearing a red jersey number 17, sitting on a bench with a towel over his head",
     "line": "Jamal Musiala slammed his fist against the locker. Michael Olise sat in silence.",
     "move": "Musiala punches the locker door again while Olise pulls the towel off and looks up"},
    {"image": "a real human football coach in a dark suit at a press conference table with microphones and camera flashes, angry face, pointing forward, Harry Kane in a red jersey sitting beside him with a hard face",
     "line": "In the press room, the coach said one thing: this is not how champions answer. Kane sat beside him and nodded.",
     "move": "the coach leans on the table and points at the reporters while Kane leans forward and nods hard"},
    {"image": "Harry Kane and Alphonso Davies in red jerseys sitting on the grass of the empty night pitch of a huge dark stadium, looking up at the floodlights, a football beside them",
     "line": "Later that night, Kane and Davies stayed behind on the empty pitch.",
     "move": "Kane clenches both fists and looks up at the stadium lights while Davies nods slowly with a hard face"},
    {"image": "Bayern Munich players Harry Kane, Jamal Musiala, Joshua Kimmich, Michael Olise and Alphonso Davies in red kits standing in a tight circle in the dressing room with arms around each other, the coach in the middle, fired up",
     "line": "Then Kane, Musiala, Kimmich and Olise stood up. Next match, we answer on the pitch.",
     "move": "the whole team tightens the circle, raises their fists together and shouts"},
    {"image": "Harry Kane in a red jersey smashing a football into the top corner of the net in a packed night stadium, goalkeeper beaten, teammates Jamal Musiala and Michael Olise in red sprinting toward him",
     "line": "And in the next match, Kane fired one into the top corner. Musiala and Olise sprinted to him. Revenge is coming.",
     "move": "Kane screams at the crowd with arms wide while Musiala and Olise jump on him"},
]

SOCCER_POST_PSG = [
    {     "image": "wide shot of a packed Ligue 1 stadium at night after the final whistle, Paris Saint-Germain players in navy blue kits on their knees on the pitch, opposing fans celebrating in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the opposing fans jump and scream in the stands while the navy blue players drop their heads on the grass"},
    {"image": "Ousmane Dembele, a real human football star with short dark hair, wearing a navy blue jersey with a red stripe number 10, sitting alone on a bench in the dressing room with his head down, sweat on his face, Vitinha, a real human football star with short dark hair, wearing a navy blue jersey number 17, sitting beside him with his head down",
     "line": "Ousmane Dembele sat alone on the bench. Vitinha sat next to him and said nothing.",
     "move": "Dembele buries his face in his hands then lifts his head while Vitinha shakes his head slowly"},
    {"image": "Bradley Barcola, a real human football star with short dark hair, wearing a navy blue jersey number 29, slamming his fist against a metal locker in the dressing room, angry face, Achraf Hakimi, a real human football star with short dark hair, wearing a navy blue jersey number 2, sitting on a bench with a towel over his head",
     "line": "Bradley Barcola slammed his fist against the locker. Achraf Hakimi sat in silence.",
     "move": "Barcola punches the locker door again while Hakimi pulls the towel off and looks up"},
    {"image": "a real human football coach in a dark suit at a press conference table with microphones and camera flashes, angry face, pointing forward, Ousmane Dembele in a navy blue jersey sitting beside him with a hard face",
     "line": "In the press room, the coach said one thing: this is not how champions answer. Dembele sat beside him and nodded.",
     "move": "the coach leans on the table and points at the reporters while Dembele leans forward and nods hard"},
    {"image": "Ousmane Dembele and Marquinhos in navy blue jerseys sitting on the grass of the empty night pitch of a huge dark stadium, looking up at the floodlights, a football beside them",
     "line": "Later that night, Dembele and Marquinhos stayed behind on the empty pitch.",
     "move": "Dembele clenches both fists and looks up at the stadium lights while Marquinhos nods slowly with a hard face"},
    {"image": "Paris Saint-Germain players Ousmane Dembele, Bradley Barcola, Vitinha, Achraf Hakimi and Marquinhos in navy blue kits standing in a tight circle in the dressing room with arms around each other, the coach in the middle, fired up",
     "line": "Then Dembele, Barcola, Vitinha and Hakimi stood up. Next match, we answer on the pitch.",
     "move": "the whole team tightens the circle, raises their fists together and shouts"},
    {"image": "Ousmane Dembele in a navy blue jersey smashing a football into the top corner of the net in a packed night stadium, goalkeeper beaten, teammates Bradley Barcola and Achraf Hakimi in navy blue sprinting toward him",
     "line": "And in the next match, Dembele fired one into the top corner. Barcola and Hakimi sprinted to him. Revenge is coming.",
     "move": "Dembele screams at the crowd with arms wide while Barcola and Hakimi jump on him"},
]

# --------------------------------------------------------------------------
# Win stories: today's big European match result when the big club wins.
# Same famous stars, moving and doing an action in every scene.
# --------------------------------------------------------------------------

SOCCER_WIN_MANCITY = [
    {"image": "wide shot of a packed Premier League stadium at night after the final whistle, Manchester City players in sky blue kits celebrating on the pitch, sky blue fans going wild in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the sky blue players run toward the corner flag with arms raised while the fans jump and wave scarves"},
    {"image": "Erling Haaland, a real human football star with long blond hair tied back, wearing a sky blue jersey number 9, smiling and pumping his fists in the dressing room, Rodri, a real human football star with short dark hair and a beard, wearing a sky blue jersey number 16, clapping beside him",
     "line": "Erling Haaland led the way. Rodri clapped beside him.",
     "move": "Haaland pumps both fists and laughs while Rodri claps harder and points at the badge on his sky blue shirt"},
    {"image": "Phil Foden, a real human football star with short light brown hair, wearing a sky blue jersey number 47, and Bernardo Silva, a real human football star with long dark curly hair, wearing a sky blue jersey number 20, celebrating in the dressing room with a speaker behind them",
     "line": "In the dressing room, Phil Foden and Bernardo Silva turned the music up.",
     "move": "Foden jumps up shaking his fists while Bernardo spins his shirt above his head"},
    {"image": "a real human football coach in a dark suit and sky blue tie at a press conference table with microphones and camera flashes, smiling, Erling Haaland in a sky blue jersey sitting beside him smiling",
     "line": "In the press room, the coach said one thing: this is how champions answer. Haaland smiled beside him.",
     "move": "the coach nods and points at the reporters while Haaland pats the table and smiles"},
    {"image": "Erling Haaland and Bernardo Silva in sky blue jerseys standing on the pitch of a huge dark stadium at night after the match, looking up at the floodlights, a football under Haaland's arm",
     "line": "Later that night, Haaland and Bernardo stood on the empty pitch and looked at the lights.",
     "move": "Haaland lifts the football in one hand and roars with joy while Bernardo claps and points at the crowd"},
    {"image": "Manchester City players Phil Foden, Rodri, Ruben Dias, Jeremy Doku and Erling Haaland in sky blue kits standing in a tight huddle in the dressing room with arms around each other, smiling",
     "line": "Then Foden, Rodri, Dias and Doku shouted together: next match, we go again.",
     "move": "the whole team tightens the circle, jumps together and roars"},
    {"image": "Erling Haaland in a sky blue jersey smashing a football into the top corner of the net in a packed night stadium, teammates Phil Foden and Jeremy Doku in sky blue sprinting toward him",
     "line": "And in the next match, Haaland did it again. Foden and Doku ran straight to him. This team is coming for everything.",
     "move": "Haaland screams with arms wide while Foden and Doku jump on him"},
]

SOCCER_WIN_REAL = [
    {"image": "wide shot of a packed La Liga stadium at night after the final whistle, Real Madrid players in white kits celebrating on the pitch, white fans going wild in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the white shirts run toward the corner flag with arms raised while the fans jump and wave white flags"},
    {"image": "Kylian Mbappe, a real human football star with short dark hair, wearing a white jersey number 9, smiling and clapping in the dressing room, Vinicius Junior, a real human football star with short dark curly hair, wearing a white jersey number 7, grinning beside him with a towel around his neck",
     "line": "Kylian Mbappe led the way. Vinicius Junior grinned beside him.",
     "move": "Mbappe claps and laughs while Vinicius jumps up and points at the badge on his white shirt"},
    {"image": "Jude Bellingham, a real human football star with short dark hair, wearing a white jersey number 5, and Rodrygo, a real human football star with short dark hair, wearing a white jersey number 11, celebrating in the dressing room",
     "line": "In the dressing room, Jude Bellingham and Rodrygo danced across the floor.",
     "move": "Bellingham jumps and pumps his fists while Rodrygo spins around with his arms wide"},
    {"image": "a real human football coach in a dark suit at a press conference table with microphones and camera flashes, smiling, Kylian Mbappe in a white jersey sitting beside him smiling",
     "line": "In the press room, the coach said one thing: this is how champions answer. Mbappe smiled beside him.",
     "move": "the coach nods and points at the reporters while Mbappe pats the table and smiles"},
    {"image": "Kylian Mbappe and Federico Valverde, a real human football star with short light brown hair and a beard wearing a white jersey number 15, standing on the pitch of a huge dark stadium at night after the match, looking up at the floodlights, a football under Mbappe's arm",
     "line": "Later that night, Mbappe and Valverde stood on the empty pitch and looked at the lights.",
     "move": "Mbappe lifts the football in one hand and roars with joy while Valverde claps and points at the crowd"},
    {"image": "Real Madrid players Kylian Mbappe, Jude Bellingham, Vinicius Junior, Rodrygo and Federico Valverde in white kits standing in a tight huddle in the dressing room with arms around each other, smiling",
     "line": "Then Mbappe, Bellingham, Vinicius and Valverde shouted together: next match, we go again.",
     "move": "the whole team tightens the circle, jumps together and roars"},
    {"image": "Kylian Mbappe in a white jersey smashing a football into the top corner of the net in a packed night stadium, teammates Vinicius Junior and Jude Bellingham in white sprinting toward him",
     "line": "And in the next match, Mbappe did it again. Vinicius and Bellingham ran straight to him. This team is coming for everything.",
     "move": "Mbappe screams with arms wide while Vinicius and Bellingham jump on him"},
]

SOCCER_WIN_INTER = [
    {"image": "wide shot of a packed Serie A stadium at night after the final whistle, Inter Milan players in blue and black striped kits celebrating on the pitch, fans going wild in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the blue and black players slide on their knees with arms raised while the fans jump and wave flags"},
    {"image": "Lautaro Martinez, a real human football star with short dark hair and a beard, wearing a blue and black striped jersey number 10, smiling and pumping his fists in the dressing room, Marcus Thuram, a real human football star with short dark hair, wearing a blue and black striped jersey number 9, laughing beside him",
     "line": "Lautaro Martinez led the way. Marcus Thuram laughed beside him.",
     "move": "Lautaro pumps both fists and roars while Thuram claps harder and points at the badge on his striped shirt"},
    {"image": "Nicolo Barella, a real human football star with short dark hair, wearing a blue and black striped jersey number 23, and Federico Dimarco, a real human football star with short dark hair, wearing a blue and black striped jersey number 32, celebrating in the dressing room",
     "line": "In the dressing room, Nicolo Barella and Federico Dimarco turned the music up.",
     "move": "Barella jumps up shaking his fists while Dimarco spins his shirt above his head"},
    {"image": "a real human football coach in a dark suit at a press conference table with microphones and camera flashes, smiling, Lautaro Martinez in a blue and black striped jersey sitting beside him smiling",
     "line": "In the press room, the coach said one thing: this is how champions answer. Lautaro smiled beside him.",
     "move": "the coach nods and points at the reporters while Lautaro pats the table and smiles"},
    {"image": "Lautaro Martinez and Alessandro Bastoni, a real human football star with short dark hair wearing a blue and black striped jersey number 95, standing on the pitch of a huge dark stadium at night after the match, looking up at the floodlights, a football under Lautaro's arm",
     "line": "Later that night, Lautaro and Bastoni stood on the empty pitch and looked at the lights.",
     "move": "Lautaro lifts the football in one hand and roars with joy while Bastoni claps and points at the crowd"},
    {"image": "Inter Milan players Lautaro Martinez, Nicolo Barella, Marcus Thuram, Federico Dimarco and Alessandro Bastoni in blue and black striped kits standing in a tight huddle in the dressing room with arms around each other, smiling",
     "line": "Then Lautaro, Barella, Thuram and Dimarco shouted together: next match, we go again.",
     "move": "the whole team tightens the circle, jumps together and roars"},
    {"image": "Lautaro Martinez in a blue and black striped jersey smashing a football into the top corner of the net in a packed night stadium, teammates Marcus Thuram and Nicolo Barella sprinting toward him",
     "line": "And in the next match, Lautaro did it again. Thuram and Barella ran straight to him. This team is coming for everything.",
     "move": "Lautaro screams with arms wide while Thuram and Barella jump on him"},
]

SOCCER_WIN_BAYERN = [
    {"image": "wide shot of a packed Bundesliga stadium at night after the final whistle, Bayern Munich players in red kits celebrating on the pitch, fans going wild in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the red shirts run toward the fans with arms raised while the crowd jumps and waves red flags"},
    {"image": "Harry Kane, a real human football star with short light brown hair and a beard, wearing a red jersey number 9, smiling and pumping his fists in the dressing room, Joshua Kimmich, a real human football star with short light brown hair, wearing a red jersey number 6, clapping beside him",
     "line": "Harry Kane led the way. Joshua Kimmich clapped beside him.",
     "move": "Kane pumps both fists and laughs while Kimmich claps harder and points at the badge on his red shirt"},
    {"image": "Jamal Musiala, a real human football star with short dark curly hair, wearing a red jersey number 42, and Michael Olise, a real human football star with short dark hair, wearing a red jersey number 17, celebrating in the dressing room",
     "line": "In the dressing room, Jamal Musiala and Michael Olise turned the music up.",
     "move": "Musiala jumps up shaking his fists while Olise spins his shirt above his head"},
    {"image": "a real human football coach in a dark suit at a press conference table with microphones and camera flashes, smiling, Harry Kane in a red jersey sitting beside him smiling",
     "line": "In the press room, the coach said one thing: this is how champions answer. Kane smiled beside him.",
     "move": "the coach nods and points at the reporters while Kane pats the table and smiles"},
    {"image": "Harry Kane and Alphonso Davies, a real human football star with short dark hair wearing a red jersey number 19, standing on the pitch of a huge dark stadium at night after the match, looking up at the floodlights, a football under Kane's arm",
     "line": "Later that night, Kane and Davies stood on the empty pitch and looked at the lights.",
     "move": "Kane lifts the football in one hand and roars with joy while Davies claps and points at the crowd"},
    {"image": "Bayern Munich players Harry Kane, Jamal Musiala, Joshua Kimmich, Michael Olise and Alphonso Davies in red kits standing in a tight huddle in the dressing room with arms around each other, smiling",
     "line": "Then Kane, Musiala, Kimmich and Olise shouted together: next match, we go again.",
     "move": "the whole team tightens the circle, jumps together and roars"},
    {"image": "Harry Kane in a red jersey smashing a football into the top corner of the net in a packed night stadium, teammates Jamal Musiala and Michael Olise in red sprinting toward him",
     "line": "And in the next match, Kane did it again. Musiala and Olise ran straight to him. This team is coming for everything.",
     "move": "Kane screams with arms wide while Musiala and Olise jump on him"},
]

SOCCER_WIN_PSG = [
    {"image": "wide shot of a packed Ligue 1 stadium at night after the final whistle, Paris Saint-Germain players in navy blue kits celebrating on the pitch, fans going wild in the stands, floodlights",
     "line": "{Idea}. Nobody could believe it.",
     "move": "the navy blue players run toward the corner flag with arms raised while the fans jump and wave navy flags"},
    {"image": "Ousmane Dembele, a real human football star with short dark hair, wearing a navy blue jersey with a red stripe number 10, smiling and pumping his fists in the dressing room, Vitinha, a real human football star with short dark hair, wearing a navy blue jersey number 17, clapping beside him",
     "line": "Ousmane Dembele led the way. Vitinha clapped beside him.",
     "move": "Dembele pumps both fists and laughs while Vitinha claps harder and points at the badge on his navy blue shirt"},
    {"image": "Bradley Barcola, a real human football star with short dark hair, wearing a navy blue jersey number 29, and Achraf Hakimi, a real human football star with short dark hair, wearing a navy blue jersey number 2, celebrating in the dressing room",
     "line": "In the dressing room, Bradley Barcola and Achraf Hakimi turned the music up.",
     "move": "Barcola jumps up shaking his fists while Hakimi spins his shirt above his head"},
    {"image": "a real human football coach in a dark suit at a press conference table with microphones and camera flashes, smiling, Ousmane Dembele in a navy blue jersey sitting beside him smiling",
     "line": "In the press room, the coach said one thing: this is how champions answer. Dembele smiled beside him.",
     "move": "the coach nods and points at the reporters while Dembele pats the table and smiles"},
    {"image": "Ousmane Dembele and Marquinhos, a real human football star with short dark hair wearing a navy blue jersey number 5, standing on the pitch of a huge dark stadium at night after the match, looking up at the floodlights, a football under Dembele's arm",
     "line": "Later that night, Dembele and Marquinhos stood on the empty pitch and looked at the lights.",
     "move": "Dembele lifts the football in one hand and roars with joy while Marquinhos claps and points at the crowd"},
    {"image": "Paris Saint-Germain players Ousmane Dembele, Bradley Barcola, Vitinha, Achraf Hakimi and Marquinhos in navy blue kits standing in a tight huddle in the dressing room with arms around each other, smiling",
     "line": "Then Dembele, Barcola, Vitinha and Hakimi shouted together: next match, we go again.",
     "move": "the whole team tightens the circle, jumps together and roars"},
    {"image": "Ousmane Dembele in a navy blue jersey smashing a football into the top corner of the net in a packed night stadium, teammates Bradley Barcola and Achraf Hakimi in navy blue sprinting toward him",
     "line": "And in the next match, Dembele did it again. Barcola and Hakimi ran straight to him. This team is coming for everything.",
     "move": "Dembele screams with arms wide while Barcola and Hakimi jump on him"},
]

# --------------------------------------------------------------------------
# Real-match soccer comedy with character voices
# --------------------------------------------------------------------------

def _soccer_club(name, aliases, big=True, kit="", stars=(), coach=None):
    if not coach:
        coach = (f"the {name} coach", f"a real human football coach in a dark suit standing in the {name} locker room, photorealistic live-action photo", "coach_es")
    return {
        "name": name,
        "aliases": tuple(a.lower() for a in aliases),
        "big": bool(big),
        "kit": kit or f"{name} jersey",
        "stars": tuple(stars),
        "coach": coach,
    }


SOCCER_CLUBS = [
    _soccer_club("Barcelona", ("barcelona", "barca", "barça", "fc barcelona", "blaugrana", "blaugranes"), True, "blue and red Barcelona jersey", (
        ("Lamine Yamal", "Lamine Yamal, a real human football star with short dark curly hair wearing a blue and red Barcelona jersey number 10", "yamal"),
        ("Raphinha", "Raphinha, a real human football star with short dark hair wearing a blue and red Barcelona jersey number 11", "raphinha"),
    ), ("the Barcelona coach", "a real human football coach in a black jacket standing in the Barcelona locker room, photorealistic live-action photo", "coach_es")),
    _soccer_club("Real Madrid", ("real madrid", "real madrid cf", "los blancos", "merengues"), True, "white Real Madrid jersey", (
        ("Kylian Mbappe", "Kylian Mbappe, a real human football star with short dark hair wearing a white Real Madrid jersey number 9", "mbappe"),
        ("Jude Bellingham", "Jude Bellingham, a real human football star with short dark hair wearing a white Real Madrid jersey number 5", "bellingham"),
    ), ("the Real Madrid coach", "a real human football coach in a dark suit standing in the Real Madrid locker room, photorealistic live-action photo", "coach_es")),
    _soccer_club("Manchester City", ("manchester city", "man city", "mcfc"), True, "sky blue Manchester City jersey", (
        ("Erling Haaland", "Erling Haaland, a real human football star with long blond hair wearing a sky blue Manchester City jersey number 9", "haaland"),
        ("Phil Foden", "Phil Foden, a real human football star with short hair wearing a sky blue Manchester City jersey number 47", "foden"),
    ), ("the Manchester City coach", "a real human football coach in a dark suit and sky blue tie standing in the Manchester City locker room, photorealistic live-action photo", "coach_es")),
    _soccer_club("Liverpool", ("liverpool",), True, "red Liverpool jersey", (
        ("Mohamed Salah", "Mohamed Salah, a real human football star with short dark hair wearing a red Liverpool jersey number 11", "salah"),
        ("Virgil van Dijk", "Virgil van Dijk, a real human football star with short dark hair wearing a red Liverpool jersey number 4", "vandijk"),
    ), ("the Liverpool coach", "a real human football coach in a dark suit standing in the Liverpool locker room, photorealistic live-action photo", "coach_uk")),
    _soccer_club("Arsenal", ("arsenal",), True, "red and white Arsenal jersey", (
        ("Bukayo Saka", "Bukayo Saka, a real human football star with short dark hair wearing a red and white Arsenal jersey number 7", "saka"),
        ("Declan Rice", "Declan Rice, a real human football star with short brown hair wearing a red and white Arsenal jersey number 41", "rice"),
    ), ("the Arsenal coach", "a real human football coach in a dark suit standing in the Arsenal locker room, photorealistic live-action photo", "coach_es")),
    _soccer_club("Manchester United", ("manchester united", "man utd", "man united", "mufc"), True, "red Manchester United jersey", (
        ("Bruno Fernandes", "Bruno Fernandes, a real human football star with short dark hair wearing a red Manchester United jersey number 8", "bruno"),
        ("Kobbie Mainoo", "Kobbie Mainoo, a real human football star with short dark hair wearing a red Manchester United jersey number 37", "mainoo"),
    ), ("the Manchester United coach", "a real human football coach in a dark suit standing in the Manchester United locker room, photorealistic live-action photo", "coach_uk")),
    _soccer_club("Chelsea", ("chelsea",), True, "blue Chelsea jersey", (
        ("Cole Palmer", "Cole Palmer, a real human football star with short brown hair wearing a blue Chelsea jersey number 20", "palmer"),
        ("Enzo Fernandez", "Enzo Fernandez, a real human football star with short dark hair wearing a blue Chelsea jersey number 8", "enzo"),
    ), ("the Chelsea coach", "a real human football coach in a dark suit standing in the Chelsea locker room, photorealistic live-action photo", "coach_es")),
    _soccer_club("Tottenham Hotspur", ("tottenham", "spurs", "tottenham hotspur"), True, "white Tottenham jersey", (
        ("James Maddison", "James Maddison, a real human football star with short brown hair wearing a white Tottenham jersey number 10", "maddison"),
        ("Cristian Romero", "Cristian Romero, a real human football star with short dark hair wearing a white Tottenham jersey number 17", "romero"),
    ), ("the Tottenham coach", "a real human football coach in a dark suit standing in the Tottenham locker room, photorealistic live-action photo", "coach_au")),
    _soccer_club("Bayern Munich", ("bayern munich", "bayern", "fc bayern", "bayern munchen", "bayern münchen", "fc bayern munchen", "fc bayern münchen"), True, "red Bayern Munich jersey", (
        ("Harry Kane", "Harry Kane, a real human football star with short blond hair wearing a red Bayern Munich jersey number 9", "kane"),
        ("Jamal Musiala", "Jamal Musiala, a real human football star with short dark hair wearing a red Bayern Munich jersey number 42", "musiala"),
    ), ("the Bayern Munich coach", "a real human football coach in a dark suit standing in the Bayern Munich locker room, photorealistic live-action photo", "coach_de")),
    _soccer_club("Paris Saint-Germain", ("paris saint-germain", "psg", "paris"), True, "navy blue PSG jersey", (
        ("Ousmane Dembele", "Ousmane Dembele, a real human football star with short dark hair wearing a navy blue PSG jersey number 10", "dembele"),
        ("Achraf Hakimi", "Achraf Hakimi, a real human football star with short dark hair wearing a navy blue PSG jersey number 2", "hakimi"),
    ), ("the PSG coach", "a real human football coach in a dark suit standing in the PSG locker room, photorealistic live-action photo", "coach_es")),
    _soccer_club("Inter Milan", ("inter milan", "inter", "internazionale", "inter milano", "nerazzurri", "fc internazionale", "fc internazionale milano"), True, "blue and black Inter jersey", (
        ("Lautaro Martinez", "Lautaro Martinez, a real human football star with short dark hair wearing a blue and black Inter jersey number 10", "lautaro"),
        ("Nicolo Barella", "Nicolo Barella, a real human football star with short brown hair wearing a blue and black Inter jersey number 23", "barella"),
    ), ("the Inter coach", "a real human football coach in a dark suit standing in the Inter locker room, photorealistic live-action photo", "coach_it")),
    _soccer_club("AC Milan", ("ac milan", "milan", "rossoneri"), True, "red and black AC Milan jersey", (
        ("Rafael Leao", "Rafael Leao, a real human football star with short dark hair wearing a red and black AC Milan jersey number 10", "leao"),
        ("Christian Pulisic", "Christian Pulisic, a real human football star with short brown hair wearing a red and black AC Milan jersey number 11", "pulisic"),
    ), ("the AC Milan coach", "a real human football coach in a dark suit standing in the AC Milan locker room, photorealistic live-action photo", "coach_it")),
    _soccer_club("Juventus", ("juventus", "juve", "juventus fc", "juventus turin"), True, "black and white Juventus jersey", (
        ("Dusan Vlahovic", "Dusan Vlahovic, a real human football star with short dark hair wearing a black and white Juventus jersey number 9", "vlahovic"),
        ("Kenan Yildiz", "Kenan Yildiz, a real human football star with short dark hair wearing a black and white Juventus jersey number 10", "yildiz"),
    ), ("the Juventus coach", "a real human football coach in a dark suit standing in the Juventus locker room, photorealistic live-action photo", "coach_it")),
    _soccer_club("Napoli", ("napoli", "ssc napoli"), True, "sky blue Napoli jersey", (
        ("Romelu Lukaku", "Romelu Lukaku, a real human football star with short dark hair wearing a sky blue Napoli jersey", "lukaku"),
        ("Kevin De Bruyne", "Kevin De Bruyne, a real human football star with short reddish-blond hair wearing a sky blue Napoli jersey", "debruyne"),
    ), ("the Napoli coach", "a real human football coach in a dark suit standing in the Napoli locker room, photorealistic live-action photo", "coach_it")),
    _soccer_club("Atletico Madrid", ("atletico madrid", "atletico", "atleti", "atlético madrid", "atlético", "atletico de madrid", "atlético de madrid", "colchoneros", "los colchoneros"), True, "red and white Atletico Madrid jersey", (
        ("Antoine Griezmann", "Antoine Griezmann, a real human football star with short hair wearing a red and white Atletico Madrid jersey number 7", "griezmann"),
        ("Julian Alvarez", "Julian Alvarez, a real human football star with short brown hair wearing a red and white Atletico Madrid jersey number 19", "alvarez"),
    ), ("the Atletico Madrid coach", "a real human football coach in a dark suit standing in the Atletico Madrid locker room, photorealistic live-action photo", "coach_es")),
    _soccer_club("Borussia Dortmund", ("borussia dortmund", "dortmund", "bvb", "bvb 09"), True, "yellow and black Dortmund jersey", (
        ("Serhou Guirassy", "Serhou Guirassy, a real human football star with short dark hair wearing a yellow and black Dortmund jersey number 9", "guirassy"),
        ("Karim Adeyemi", "Karim Adeyemi, a real human football star with short dark hair wearing a yellow and black Dortmund jersey number 27", "adeyemi"),
    ), ("the Dortmund coach", "a real human football coach in a dark suit standing in the Dortmund locker room, photorealistic live-action photo", "coach_de")),
    _soccer_club("Benfica", ("benfica",), True),
    _soccer_club("Porto", ("porto",), True),
    _soccer_club("Ajax", ("ajax",), True),
    _soccer_club("Roma", ("roma",), True),
    _soccer_club("Lazio", ("lazio",), True),
    _soccer_club("Sevilla", ("sevilla",), True),
    _soccer_club("Newcastle United", ("newcastle united", "newcastle", "magpies", "nufc"), True),
    _soccer_club("Aston Villa", ("aston villa", "villa"), True),
    _soccer_club("Brighton", ("brighton", "brighton and hove albion", "brighton & hove albion", "seagulls"), False),
    _soccer_club("West Ham", ("west ham", "west ham united", "hammers"), False),
    _soccer_club("Everton", ("everton", "toffees"), False),
    _soccer_club("Fiorentina", ("fiorentina", "acf fiorentina"), False),
    _soccer_club("Lyon", ("lyon", "olympique lyon", "olympique lyonnais"), True),
    _soccer_club("Monaco", ("monaco", "as monaco"), True),
    _soccer_club("Bayer Leverkusen", ("bayer leverkusen", "leverkusen", "bayer 04", "bayer 04 leverkusen"), True),
    _soccer_club("RB Leipzig", ("rb leipzig", "leipzig", "rasenballsport leipzig", "rbl"), True),
    _soccer_club("Galatasaray", ("galatasaray",), True),
    _soccer_club("Fenerbahce", ("fenerbahce", "fenerbahçe", "fener"), True),
    _soccer_club("Celtic", ("celtic", "glasgow celtic", "bhoys"), True),
    _soccer_club("Rangers", ("rangers", "glasgow rangers"), True),
    _soccer_club("Al Nassr", ("al nassr", "al-nassr", "alnassr"), True),
    _soccer_club("Inter Miami", ("inter miami", "inter miami cf"), True),
    _soccer_club("Sporting CP", ("sporting cp", "sporting lisbon", "sporting portugal", "sporting club de portugal"), True),
]

for _small_name in (
    "Bournemouth", "Sunderland", "Bradford", "Elche", "Getafe", "Osasuna", "Celta Vigo", "Mallorca",
    "Rayo Vallecano", "Alaves", "Espanyol", "Girona", "Valencia", "Real Betis", "Villarreal",
    "Athletic Club", "Real Sociedad", "Lens", "Strasbourg", "Nantes", "Rennes", "Nice", "Lille",
    "Brest", "Toulouse", "Auxerre", "Le Havre", "Metz", "Lorient", "Reims", "Angers", "Paris FC",
    "Fulham", "Brentford", "Crystal Palace", "Wolves", "Nottingham Forest", "Leeds", "Burnley",
    "Sheffield United", "Watford", "Norwich", "Southampton", "Leicester", "Ipswich", "Coventry",
    "Middlesbrough", "West Brom", "Stoke", "Swansea", "Cardiff", "Hull", "QPR", "Millwall",
    "Preston", "Blackburn", "Derby", "Portsmouth", "Oxford", "Wrexham", "Birmingham", "Torino",
    "Lecce", "Como", "Udinese", "Genoa", "Cagliari", "Hellas Verona", "Parma", "Sassuolo",
    "Cremonese", "Pisa", "Atalanta", "Bologna", "Augsburg", "Mainz 05", "Werder Bremen",
    "Union Berlin", "St. Pauli", "Heidenheim", "Hoffenheim", "Wolfsburg", "Borussia Monchengladbach",
    "FC Koln", "Stuttgart", "Freiburg", "Eintracht Frankfurt",
):
    _aliases = {
        "Athletic Club": ("athletic club", "athletic bilbao", "bilbao", "basques", "athletic club bilbao", "athletic club de bilbao"),
        "Alaves": ("alaves", "alavés", "deportivo alaves", "deportivo alavés"),
        "Real Betis": ("real betis", "betis", "real betis balompie", "real betis balompié", "verdiblancos"),
        "Celta Vigo": ("celta vigo", "celta de vigo"),
        "Rayo Vallecano": ("rayo vallecano", "rayo"),
        "Real Sociedad": ("real sociedad", "la real"),
        "Crystal Palace": ("crystal palace", "palace"),
        "Hull": ("hull", "hull city"),
        "Wolves": ("wolves", "wolverhampton", "wolverhampton wanderers"),
        "Brighton": ("brighton", "brighton and hove albion", "brighton & hove albion"),
        "Bournemouth": ("bournemouth", "afc bournemouth"),
        "Nottingham Forest": ("nottingham forest", "forest"),
        "Sheffield United": ("sheffield united", "sheffield utd"),
        "West Brom": ("west brom", "west bromwich albion"),
        "West Ham": ("west ham", "west ham united"),
        "QPR": ("qpr", "queens park rangers"),
        "Leeds": ("leeds", "leeds united"),
        "Norwich": ("norwich", "norwich city"),
        "Stoke": ("stoke", "stoke city"),
        "Swansea": ("swansea", "swansea city"),
        "Cardiff": ("cardiff", "cardiff city"),
        "Derby": ("derby", "derby county"),
        "Preston": ("preston", "preston north end"),
        "Blackburn": ("blackburn", "blackburn rovers"),
        "Birmingham": ("birmingham", "birmingham city"),
        "Coventry": ("coventry", "coventry city"),
        "Ipswich": ("ipswich", "ipswich town"),
        "Leicester": ("leicester", "leicester city"),
        "Sheffield United": ("sheffield united", "sheffield utd", "blades"),
        "West Brom": ("west brom", "west bromwich albion", "wba", "baggies"),
        "Middlesbrough": ("middlesbrough", "boro"),
        "Portsmouth": ("portsmouth", "pompey"),
        "Oxford": ("oxford", "oxford united", "oxford utd"),
        "Bradford": ("bradford", "bradford city"),
        "Rennes": ("rennes", "stade rennais", "stade rennes"),
        "Lille": ("lille", "losc", "losc lille"),
        "Brest": ("brest", "stade brestois", "stade brest"),
        "Nice": ("nice", "ogc nice"),
        "Strasbourg": ("strasbourg", "rc strasbourg"),
        "Nantes": ("nantes", "fc nantes"),
        "Reims": ("reims", "stade de reims", "stade reims"),
        "Angers": ("angers", "sco angers"),
        "Auxerre": ("auxerre", "aj auxerre"),
        "Le Havre": ("le havre", "ac le havre"),
        "Metz": ("metz", "fc metz"),
        "Lorient": ("lorient", "fc lorient"),
        "Toulouse": ("toulouse", "toulouse fc"),
        "Lens": ("lens", "rc lens"),
        "Torino": ("torino", "torino fc"),
        "Hellas Verona": ("hellas verona", "verona", "hellas"),
        "Bologna": ("bologna", "bologna fc"),
        "Atalanta": ("atalanta", "atalanta bc"),
        "Como": ("como", "como 1907"),
        "Parma": ("parma", "parma calcio"),
        "Lecce": ("lecce", "us lecce"),
        "Udinese": ("udinese", "udinese calcio"),
        "Genoa": ("genoa", "genoa cfc"),
        "Cagliari": ("cagliari", "cagliari calcio"),
        "Pisa": ("pisa", "pisa sc"),
        "Sassuolo": ("sassuolo", "us sassuolo"),
        "Cremonese": ("cremonese", "us cremonese"),
        "Augsburg": ("augsburg", "fc augsburg"),
        "Mainz 05": ("mainz 05", "mainz", "1. fsv mainz 05"),
        "Werder Bremen": ("werder bremen", "werder"),
        "Union Berlin": ("union berlin", "1. fc union berlin"),
        "St. Pauli": ("st. pauli", "st pauli", "fc st. pauli", "fc st pauli", "sankt pauli"),
        "Heidenheim": ("heidenheim", "1. fc heidenheim"),
        "Hoffenheim": ("hoffenheim", "tsg hoffenheim"),
        "Wolfsburg": ("wolfsburg", "vfl wolfsburg"),
        "Borussia Monchengladbach": ("borussia monchengladbach", "borussia mönchengladbach", "monchengladbach", "mönchengladbach", "gladbach"),
        "FC Koln": ("fc koln", "koln", "köln", "1. fc koln", "1. fc köln"),
        "Stuttgart": ("stuttgart", "vfb stuttgart"),
        "Freiburg": ("freiburg", "sc freiburg"),
        "Eintracht Frankfurt": ("eintracht frankfurt", "frankfurt"),
    }.get(_small_name, (_small_name,))
    SOCCER_CLUBS.append(_soccer_club(_small_name, _aliases, False))

for _big_name, _big_aliases in (
    ("PSV Eindhoven", ("psv eindhoven", "psv")),
    ("Feyenoord", ("feyenoord", "feyenoord rotterdam")),
    ("Braga", ("braga", "sc braga", "sporting braga")),
    ("Beşiktaş", ("beşiktaş", "besiktas", "bjk")),
    ("Trabzonspor", ("trabzonspor", "trabzon")),
    ("Al Hilal", ("al hilal", "al-hilal", "alhilal")),
    ("Al Ittihad", ("al ittihad", "al-ittihad", "alittihad")),
    ("Al Ahli", ("al ahli", "al-ahli", "alahli")),
):
    SOCCER_CLUBS.append(_soccer_club(_big_name, _big_aliases, True))

SOCCER_CLUB_INFO = {c["name"]: c for c in SOCCER_CLUBS}


def register_soccer_club(name, aliases=(), big=False):
    """Add a real club found on FotMob so new leagues can make videos."""
    clean = " ".join(str(name or "").split())
    if not clean:
        return ""
    low = clean.lower()
    with _SOCCER_CLUB_LOCK:
        if clean in SOCCER_CLUB_INFO:
            return clean
        for info in SOCCER_CLUBS:
            if low == info["name"].lower() or low in info.get("aliases", ()):
                return info["name"]
        info = _soccer_club(clean, (low,) + tuple(a.lower() for a in aliases if a), big)
        SOCCER_CLUBS.append(info)
        SOCCER_CLUB_INFO[clean] = info
        return clean


SOCCER_COMPETITIONS = (
    ("Champions League", ("champions league", "ucl")),
    ("Europa League", ("europa league", "uel")),
    ("Conference League", ("conference league", "uecl")),
    ("Premier League", ("premier league", "epl")),
    ("Championship", ("championship", "efl championship")),
    ("Carabao Cup", ("carabao cup", "efl cup")),
    ("FA Cup", ("fa cup",)),
    ("LaLiga 2", ("laliga2", "la liga 2", "laliga 2", "segunda division")),
    ("La Liga", ("la liga", "laliga")),
    ("Serie A", ("serie a",)),
    ("2. Bundesliga", ("2. bundesliga", "2 bundesliga", "zweite bundesliga")),
    ("Bundesliga", ("bundesliga",)),
    ("Ligue 1", ("ligue 1",)),
    ("Ligue 2", ("ligue 2",)),
    ("Serie B", ("serie b",)),
    ("Eerste Divisie", ("eerste divisie",)),
    ("Super League 1", ("super league 1", "greek super league")),
    ("Ekstraklasa", ("ekstraklasa",)),
    ("J. League", ("j. league", "j1 league", "j league")),
    ("Eredivisie", ("eredivisie", "dutch eredivisie")),
    ("Liga Portugal", ("liga portugal", "primeira liga", "liga betclic")),
    ("Süper Lig", ("süper lig", "super lig", "turkey super lig")),
    ("Premiership", ("premiership", "scottish premiership")),
    ("Superligaen", ("superligaen", "danish superliga")),
    ("Eliteserien", ("eliteserien", "norwegian eliteserien")),
    ("Coppa Italia", ("coppa italia", "coppa")),
    ("Copa del Rey", ("copa del rey",)),
    ("DFB-Pokal", ("dfb-pokal", "dfb pokal")),
    ("Coupe de France", ("coupe de france",)),
    ("Club World Cup", ("club world cup",)),
    ("Super Cup", ("super cup",)),
    ("Community Shield", ("community shield",)),
    ("MLS", ("mls",)),
    ("Saudi Pro League", ("saudi pro league",)),
)

# Soccer rule (user request, 2026-12-26): soccer videos come only from the top
# 5 leagues and the three UEFA club competitions. Other leagues are off, so no
# random lower-league matches are made or uploaded.
SOCCER_ALLOWED_COMPETITIONS = frozenset({
    "Premier League",
    "La Liga",
    "Serie A",
    "Bundesliga",
    "Ligue 1",
    "Champions League",
    "Europa League",
    "Conference League",
})


def _soccer_comp_norm(text):
    value = unicodedata.normalize("NFKD", str(text or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.lower().replace("&", " and ")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def soccer_competition_from_text(text):
    """Return the canonical competition name that best fits the text.

    An exact name or alias wins first. Otherwise the longest name or alias
    wins, so '2. Bundesliga' does not match as 'Bundesliga' and 'LaLiga 2'
    does not match as 'La Liga'. Returns '' when no competition is named.
    """
    low = _soccer_comp_norm(text)
    if not low:
        return ""
    best = ""
    best_len = 0
    for name, aliases in SOCCER_COMPETITIONS:
        cands = [_soccer_comp_norm(name)] + [_soccer_comp_norm(a) for a in aliases]
        for cand in cands:
            if not cand:
                continue
            if cand == low:
                return name
            if len(cand) <= best_len:
                continue
            if re.search(r"(?<![a-z0-9])" + re.escape(cand) + r"(?![a-z0-9])", low):
                best = name
                best_len = len(cand)
    return best

SOCCER_VOICES = {
    # Player voices matched to real nationality/accent, gender and age.
    # Native-language voices give the closest free approximation of each player.
    "mbappe": {"voice": "fr-FR-YvesNeural", "edge_rate": "+10%", "edge_pitch": "+3Hz"},
    "bellingham": {"voice": "en-GB-OliverNeural", "edge_rate": "+6%", "edge_pitch": "-3Hz"},
    "yamal": {"voice": "es-ES-AlvaroNeural", "edge_rate": "+9%", "edge_pitch": "+8Hz"},
    "raphinha": {"voice": "pt-BR-AntonioNeural", "edge_rate": "+10%", "edge_pitch": "+2Hz"},
    "haaland": {"voice": "en-GB-ThomasNeural", "edge_rate": "+3%", "edge_pitch": "-5Hz"},
    "foden": {"voice": "en-GB-OliverNeural", "edge_rate": "+9%", "edge_pitch": "+2Hz"},
    "salah": {"voice": "ar-EG-ShakirNeural", "edge_rate": "+8%", "edge_pitch": "+0Hz"},
    "vandijk": {"voice": "nl-BE-ArnaudNeural", "edge_rate": "+3%", "edge_pitch": "-4Hz"},
    "saka": {"voice": "en-GB-OliverNeural", "edge_rate": "+7%", "edge_pitch": "+1Hz"},
    "rice": {"voice": "en-GB-ThomasNeural", "edge_rate": "+5%", "edge_pitch": "-2Hz"},
    "bruno": {"voice": "pt-PT-DuarteNeural", "edge_rate": "+10%", "edge_pitch": "+2Hz"},
    "mainoo": {"voice": "en-GB-OliverNeural", "edge_rate": "+4%", "edge_pitch": "-1Hz"},
    "palmer": {"voice": "en-GB-OliverNeural", "edge_rate": "+2%", "edge_pitch": "-2Hz"},
    "enzo": {"voice": "es-AR-TomasNeural", "edge_rate": "+9%", "edge_pitch": "+2Hz"},
    "maddison": {"voice": "en-GB-ThomasNeural", "edge_rate": "+8%", "edge_pitch": "+2Hz"},
    "romero": {"voice": "es-AR-TomasNeural", "edge_rate": "+4%", "edge_pitch": "-3Hz"},
    "kane": {"voice": "en-GB-ThomasNeural", "edge_rate": "+2%", "edge_pitch": "-4Hz"},
    "musiala": {"voice": "en-GB-OliverNeural", "edge_rate": "+8%", "edge_pitch": "+2Hz"},
    "dembele": {"voice": "fr-FR-YvesNeural", "edge_rate": "+13%", "edge_pitch": "+2Hz"},
    "hakimi": {"voice": "ar-MA-JamalNeural", "edge_rate": "+11%", "edge_pitch": "+2Hz"},
    "lautaro": {"voice": "es-AR-TomasNeural", "edge_rate": "+8%", "edge_pitch": "+1Hz"},
    "barella": {"voice": "it-IT-DiegoNeural", "edge_rate": "+12%", "edge_pitch": "+2Hz"},
    "leao": {"voice": "pt-PT-DuarteNeural", "edge_rate": "+13%", "edge_pitch": "+3Hz"},
    "pulisic": {"voice": "en-US-EricNeural", "edge_rate": "+6%", "edge_pitch": "+0Hz"},
    "vlahovic": {"voice": "sr-RS-NicholasNeural", "edge_rate": "+4%", "edge_pitch": "-3Hz"},
    "yildiz": {"voice": "tr-TR-AhmetNeural", "edge_rate": "+9%", "edge_pitch": "+2Hz"},
    "lukaku": {"voice": "nl-BE-ArnaudNeural", "edge_rate": "+4%", "edge_pitch": "-5Hz"},
    "debruyne": {"voice": "nl-BE-ArnaudNeural", "edge_rate": "+4%", "edge_pitch": "-1Hz"},
    "griezmann": {"voice": "fr-FR-YvesNeural", "edge_rate": "+8%", "edge_pitch": "+0Hz"},
    "alvarez": {"voice": "es-AR-TomasNeural", "edge_rate": "+9%", "edge_pitch": "+2Hz"},
    "guirassy": {"voice": "fr-FR-YvesNeural", "edge_rate": "+5%", "edge_pitch": "-3Hz"},
    "adeyemi": {"voice": "de-DE-ChristophNeural", "edge_rate": "+11%", "edge_pitch": "+2Hz"},
    "coach_es": {"voice": "es-ES-AlvaroNeural", "edge_rate": "+3%", "edge_pitch": "-3Hz"},
    "coach_uk": {"voice": "en-GB-ThomasNeural", "edge_rate": "+4%", "edge_pitch": "-2Hz"},
    "coach_it": {"voice": "it-IT-DiegoNeural", "edge_rate": "+6%", "edge_pitch": "-1Hz"},
    "coach_de": {"voice": "de-DE-ChristophNeural", "edge_rate": "+4%", "edge_pitch": "-2Hz"},
    "coach_au": {"voice": "en-AU-WilliamMultilingualNeural", "edge_rate": "+4%", "edge_pitch": "-1Hz"},
    "small_captain": {"voice": "en-GB-OliverNeural", "edge_rate": "+6%", "edge_pitch": "+0Hz"},
    "small_star": {"voice": "en-US-EricNeural", "edge_rate": "+8%", "edge_pitch": "+1Hz"},
    "small_coach": {"voice": "en-US-ChristopherNeural", "edge_rate": "+4%", "edge_pitch": "-2Hz"},
    "small_fan": {"voice": "en-GB-HollieNeural", "edge_rate": "+8%", "edge_pitch": "+2Hz"},
    "small_captain_b": {"voice": "en-AU-WilliamMultilingualNeural", "edge_rate": "+6%", "edge_pitch": "+0Hz"},
    "small_star_b": {"voice": "en-US-GuyNeural", "edge_rate": "+8%", "edge_pitch": "+1Hz"},
    "small_coach_b": {"voice": "en-US-RogerNeural", "edge_rate": "+4%", "edge_pitch": "-1Hz"},
    "small_fan_b": {"voice": "en-US-AriaNeural", "edge_rate": "+8%", "edge_pitch": "+2Hz"},
}

SOCCER_VERB_RE = re.compile(
    r"\b(sweep aside|sweeps aside|see off|sees off|see past|sees past|get past|gets past|"
    r"knock out|knocks out|dump out|dumps out|oust|ousts|eliminate|eliminates|"
    r"rout|routs|routed|thrash|thrashes|thrashed|hammer|hammers|hammered|crush|crushes|crashed|"
    r"beat|beats|defeat|defeats|stun|stuns|stunned|edge|edges|edged|sink|sinks|sunk|"
    r"down|downs|downed|fell|fells|felled|draw|draws|drew|held|hold|holds|"
    r"lose to|loses to|lost to|beaten by|fall to|falls to|fell to|slip to|slips to|slipped to|"
    r"defeated by|stunned by|upset by|downed by|held by|win|wins|won|victory over|win over|wins over|win vs|wins vs)\b",
    re.I,
)


def _soccer_find_clubs(text):
    low = text.lower()
    hits = []
    for info in SOCCER_CLUBS:
        for alias in info["aliases"]:
            start = 0
            while True:
                pos = low.find(alias, start)
                if pos < 0:
                    break
                before = low[pos - 1] if pos > 0 else " "
                after = low[pos + len(alias)] if pos + len(alias) < len(low) else " "
                if not (before.isalnum() or after.isalnum()):
                    hits.append((pos, pos + len(alias), info["name"], len(alias)))
                start = pos + 1
    hits.sort(key=lambda h: (-h[3], h[0]))
    chosen = []
    for h in hits:
        if any(not (h[1] <= c[0] or h[0] >= c[1]) for c in chosen):
            continue
        chosen.append(h)
    chosen.sort(key=lambda h: h[0])
    out = []
    for h in chosen:
        if not out or out[-1][2] != h[2]:
            out.append(h)
    return out


def parse_soccer_match(idea):
    """Read a real match idea and return teams, score, winner, competition and match type."""
    text = " ".join(str(idea or "").split())
    if not text:
        return None
    low = text.lower()
    if any(w in low for w in ("can beat", "could beat", "will beat", "would beat", "mindset", "holding",
                              "not surprised", "issues", "says", "claims", "admits", "wants", "target", "ahead")):
        return None
    clubs = _soccer_find_clubs(text)
    if not clubs:
        return None
    team_a = clubs[0][2]
    team_b = clubs[1][2] if len(clubs) > 1 else ""
    score = ""
    sm = re.search(r"(?<!\d)(\d{1,2})\s*[-–—]\s*(\d{1,2})(?!\d)", text)
    if sm and int(sm.group(1)) <= 9 and int(sm.group(2)) <= 9:
        score = f"{int(sm.group(1))}-{int(sm.group(2))}"
    tail = text[clubs[0][1]:]
    vm = SOCCER_VERB_RE.search(tail)
    verb = vm.group(1).lower() if vm else ""
    after_verb = tail[vm.end():].strip().lower() if vm else ""
    if not team_b and vm:
        rest = tail[vm.end():].strip(" :,-–—")
        rest = re.split(r"\s+(?:to|in|as|after|and|at|with|on|for|from|into|vs\.?|against)\s+|[,;:.–—]", rest, maxsplit=1)[0]
        rest = re.sub(r"^\d{1,2}\s*[-–—]\s*\d{1,2}\s*", "", rest)
        rest = re.sub(r"^(?:the\s+)", "", rest, flags=re.I).strip(" '\"")
        bad = ("league", "cup", "final", "semi", "title", "table", "europe", "playoff", "play-off",
               "award", "trophy", "season", "window", "stadium", "manager", "coach", "contract",
               "transfer", "injury", "news", "report", "gossip", "prediction", "odds", "stream",
               "tv", "tickets", "fixture", "world cup", "afcon", "fifa", "uefa", "women", "youth",
               "academy", "reserves", "grades", "rankings", "ratings", "highlights", "video", "watch",
               "preview", "live", "draw", "qualify", "relegation", "promotion")
        lead_bad = ("at ", "by ", "in ", "on ", "to ", "from ", "as ", "with ", "for ", "and ", "but ",
                    "or ", "is ", "it ", "the ", "a ", "an ", "vs ", "against ", "after ", "before ",
                    "over ", "under ", "into ", "out ", "off ", "up ", "down ")
        if (rest and len(rest.split()) <= 4 and not re.search(r"[0-9?]", rest)
                and not rest.lower().startswith(lead_bad)
                and not any(w in rest.lower() for w in bad)):
            team_b = rest
    if not team_b or team_b.lower() == team_a.lower():
        return None
    loss_words = ("lose", "loses", "lost", "beaten by", "fall to", "falls to", "fell to", "slip to",
                  "slips to", "slipped to", "defeated by", "stunned by", "upset by", "downed by")
    draw_words = ("draw", "draws", "drew", "held", "hold", "holds")
    winner = loser = ""
    defeat_by = verb in ("defeat", "defeats") and after_verb.startswith(("by ", "at ", "against "))
    if defeat_by or verb in loss_words or any(w in verb for w in ("lose", "beaten", "fall", "slip", "defeated", "stunned", "upset", "downed")):
        winner, loser = team_b, team_a
    elif verb in draw_words or any(w in verb for w in ("draw", "drew", "held", "hold")):
        winner = loser = ""
    elif verb:
        winner, loser = team_a, team_b
    elif score:
        a, b = map(int, score.split("-"))
        if a > b:
            winner, loser = team_a, team_b
        elif b > a:
            winner, loser = team_b, team_a
    else:
        return None
    if score:
        a, b = map(int, score.split("-"))
        if winner and loser:
            if a == b:
                winner = loser = ""
            elif winner == team_b:
                score = f"{b}-{a}"
            else:
                score = f"{a}-{b}"
        elif not winner and a != b:
            winner, loser = (team_a, team_b) if a > b else (team_b, team_a)
            score = f"{max(a, b)}-{min(a, b)}"
    comp = soccer_competition_from_text(text)
    info_a = SOCCER_CLUB_INFO.get(team_a, {})
    info_b = SOCCER_CLUB_INFO.get(team_b, {})
    big_a = bool(info_a.get("big"))
    big_b = bool(info_b.get("big"))
    if big_a and not big_b:
        match_type, big_team, small_team = "big_small", team_a, team_b
    elif big_b and not big_a:
        match_type, big_team, small_team = "big_small", team_b, team_a
    elif big_a and big_b:
        match_type, big_team, small_team = "big_big", team_a, team_b
    else:
        match_type, big_team, small_team = "small_small", team_a, team_b
    return {
        "raw": text, "team_a": team_a, "team_b": team_b, "score": score,
        "winner": winner, "loser": loser, "competition": comp,
        "match_type": match_type, "big_team": big_team, "small_team": small_team,
    }


def _soccer_fan_article(team):
    low = str(team or "").lower()
    if low.startswith(("uni", "udi", "use", "uto")):
        return "a"
    return "an" if low[:1] in "aeiou" else "a"


def _soccer_research_star_names(team, research):
    """Real players from this match (Player of the Match and goalscorers)."""
    if not isinstance(research, dict):
        return []
    names = []
    pom = str(research.get("player_of_match") or "").strip()
    if pom and research.get("player_of_match_team") == team:
        names.append(pom)
    for goal in research.get("goals") or []:
        if str(goal.get("team") or "") != team or goal.get("own_goal"):
            continue
        player = str(goal.get("player") or "").strip()
        if player and all(player.lower() != n.lower() for n in names):
            names.append(player)
    return names


PLAYER_FEATURES = {
    "Kylian Mbappe": "a young Black French man with warm light-brown skin, a very short black buzz cut, clean-shaven round face and slim athletic build",
    "Jude Bellingham": "a young Black British man with medium-brown skin, a short black fade with a slightly curly top, a light mustache and goatee and broad shoulders",
    "Lamine Yamal": "a young Moroccan-Spanish man with olive-brown skin, short dark curly hair, a thin mustache and slim build",
    "Raphinha": "a Brazilian man with light-brown skin, short dark hair, a goatee, arm tattoos and a lean build",
    "Erling Haaland": "a very tall Norwegian man with fair skin, long blond hair tied back in a ponytail, light stubble, a sharp jaw and a powerful build",
    "Phil Foden": "an English man with fair skin, short light-brown hair, a clean-shaven face and a stocky build",
    "Mohamed Salah": "an Egyptian man with golden-brown skin, short dark curly hair, a full dark beard and an athletic build",
    "Virgil van Dijk": "a Dutch-Surinamese man with dark brown skin, short black hair, a neat goatee and a tall powerful build",
    "Bukayo Saka": "a young Black British man with dark brown skin, short black textured hair, a clean-shaven face and a strong stocky build",
    "Declan Rice": "an English man with fair skin, short brown hair, light stubble and a tall athletic build",
    "Bruno Fernandes": "a Portuguese man with fair skin, short dark hair, a trimmed dark beard and a lean build",
    "Kobbie Mainoo": "a young Black British man with dark brown skin, short black hair with a fade, a clean-shaven face and an athletic build",
    "Cole Palmer": "a young English man with fair skin, messy short light-brown hair, a clean-shaven face and a slim build",
    "Enzo Fernandez": "an Argentine man with fair skin, short dark hair, a trimmed beard, arm tattoos and an athletic build",
    "James Maddison": "an English man with fair skin, short brown hair, a clean-shaven face and a slim build",
    "Cristian Romero": "an Argentine man with light-brown skin, short dark hair, a trimmed beard and a muscular build",
    "Harry Kane": "an English man with fair skin, short light-brown hair, a short beard and stubble and a tall strong build",
    "Jamal Musiala": "a young German-British-Nigerian man with medium-brown skin, short dark curly hair, a clean-shaven face and a slim build",
    "Ousmane Dembele": "a Black French man with dark brown skin, short black hair, a trimmed beard and goatee and a lean build",
    "Achraf Hakimi": "a Moroccan man with light-brown skin, short dark hair, a trimmed beard and an athletic build",
    "Lautaro Martinez": "an Argentine man with light-brown skin, short dark hair, a short beard and a strong build",
    "Nicolo Barella": "an Italian man with fair skin, short brown hair, a trimmed beard and an athletic build",
    "Rafael Leao": "a Black Portuguese-Angolan man with dark brown skin, short dark hair, a trimmed beard and a tall athletic build",
    "Christian Pulisic": "an American man with fair skin, short brown hair, a clean-shaven face and a lean build",
    "Dusan Vlahovic": "a Serbian man with fair skin, short dark hair, a clean-shaven face and a tall strong build",
    "Kenan Yildiz": "a young Turkish-German man with olive skin, short dark hair, a clean-shaven face and a lean build",
    "Romelu Lukaku": "a Black Belgian-Congolese man with dark brown skin, very short black hair, a full dark beard and a large muscular build",
    "Kevin De Bruyne": "a Belgian man with fair skin, short reddish-blond hair, light stubble and a lean build",
    "Antoine Griezmann": "a French man with fair skin, short light-brown hair, a short beard and a lean build",
    "Julian Alvarez": "an Argentine man with olive skin, short dark hair, light stubble and a stocky build",
    "Serhou Guirassy": "a Guinean-French man with dark brown skin, short black hair, a trimmed beard and a tall lean build",
    "Karim Adeyemi": "a young German-Nigerian man with medium-brown skin, short black hair, a clean-shaven face and a fast lean build",
    "Vinicius Junior": "a Black Brazilian man with dark brown skin, short dark curly hair, a clean-shaven face and a lean athletic build",
    "Rodrygo": "a Brazilian man with light-brown skin, short dark hair, a clean-shaven face and a lean build",
    "Federico Valverde": "a Uruguayan man with fair skin, short light-brown hair, a short beard and an athletic build",
    "Rodri": "a Spanish man with fair skin, short brown hair, light stubble and a tall strong build",
    "Bernardo Silva": "a Portuguese man with fair skin, short dark hair, a trimmed beard and a small lean build",
    "Joshua Kimmich": "a German man with fair skin, short brown hair, a short beard and a lean build",
    "Alphonso Davies": "a Black Canadian-Ghanaian man with dark brown skin, short black curly hair, a clean-shaven face and a fast athletic build",
    "Michael Olise": "a young Black French-British-Nigerian man with medium-brown skin, short dark hair, a clean-shaven face and a lean build",
    "Alessandro Bastoni": "an Italian man with fair skin, short dark hair, a trimmed beard and a tall athletic build",
    "Federico Dimarco": "an Italian man with fair skin, short dark hair, light stubble and a lean build",
    "Marcus Thuram": "a Black French-Guadeloupean man with dark brown skin, short black hair, a trimmed beard and a tall strong build",
    "Pedri": "a Spanish man with fair skin, short dark hair, a clean-shaven face and a lean build",
    "Bradley Barcola": "a young Black French-Guadeloupean man with dark brown skin, short black hair, a clean-shaven face and a lean build",
    "Vitinha": "a Portuguese man with fair skin, short dark hair, a trimmed beard and a small lean build",
    "Marquinhos": "a Black Brazilian man with dark brown skin, short black hair, a clean-shaven face and an athletic build",
    "Mason Greenwood": "a young English man with fair skin, short dark hair, a trimmed beard and an athletic build",
    "Jean-Philippe Mateta": "a Black French man with dark brown skin, short black hair, a short beard and a tall strong athletic build",
    "Bryan Mbeumo": "a Black French-Cameroonian man with dark brown skin, short black hair, a trimmed beard and a lean athletic build",
    "Oli McBurnie": "a white Scottish man with fair skin, short light-brown hair and a short beard",
}


def _soccer_player_look(name, look):
    feature = PLAYER_FEATURES.get(name)
    if feature and ", a real human football star" in look:
        return look.replace(", a real human football star", f", a real human football star, {feature}", 1)
    return look


def _soccer_cast(team, side="a", research=None):
    info = SOCCER_CLUB_INFO.get(team) or {}
    suffix = "" if side == "a" else "_b"
    kit = info.get("kit") or f"{team} jersey"
    stars = []
    for name in _soccer_research_star_names(team, research):
        feature = PLAYER_FEATURES.get(name)
        feature_part = f", {feature}" if feature else ""
        stars.append({
            "name": name,
            "look": f"{name}, a real human football star{feature_part}, wearing a {kit}, photorealistic live-action photo",
            "voice": "small_star" + suffix,
        })
    if info.get("stars"):
        for s in info["stars"]:
            if all(s[0].lower() != star["name"].lower() for star in stars):
                stars.append({"name": s[0], "look": _soccer_player_look(s[0], s[1]), "voice": s[2]})
    while len(stars) < 2:
        if not stars:
            stars.append({
                "name": f"the {team} captain",
                "look": f"a real human football captain in a {kit}, 28 years old, short hair, photorealistic live-action photo",
                "voice": "small_captain" + suffix,
            })
        else:
            stars.append({
                "name": f"the {team} number 10",
                "look": f"a real human football star in a {kit}, 24 years old, short hair, photorealistic live-action photo",
                "voice": "small_star" + suffix,
            })
    stars = stars[:2]
    if info.get("coach"):
        c = info["coach"]
        coach = {"name": c[0], "look": c[1], "voice": c[2]}
    else:
        coach = {
            "name": f"the {team} coach",
            "look": f"a real human football coach in a {team} tracksuit, 50 years old, photorealistic live-action photo",
            "voice": "small_coach" + suffix,
        }
    fan = {"name": f"{_soccer_fan_article(team)} {team} fan", "look": f"a real human {team} football fan wearing a {team} scarf, excited face, photorealistic live-action photo", "voice": "small_fan" + suffix}
    return {"team": team, "star": stars[0], "star2": stars[1], "coach": coach, "fan": fan}


def _soccer_scene(image, line, move, voice_key=None):
    line = str(line or "").strip()
    if line:
        line = line[0].upper() + line[1:]
        line = re.sub(r"(?<=[.!?]\s)([a-z])", lambda m: m.group(1).upper(), line)
    if isinstance(voice_key, dict):
        voice = dict(voice_key)
    elif voice_key:
        voice = SOCCER_VOICES.get(voice_key)
    else:
        voice = None
    return {"image": image, "line": line, "move": move, "voice": voice}


_SOCCER_VOICE_POOL = (
    "en-GB-OliverNeural", "en-GB-ThomasNeural", "en-GB-RyanNeural",
    "en-US-AndrewNeural", "en-US-BrianNeural", "en-US-ChristopherNeural", "en-US-EricNeural",
    "en-US-GuyNeural", "en-US-RogerNeural", "en-US-SteffanNeural",
    "en-AU-WilliamMultilingualNeural", "en-CA-LiamNeural", "en-IE-ConnorNeural", "en-NZ-MitchellNeural",
    "en-ZA-LukeNeural", "en-NG-AbeoNeural", "en-KE-ChilembaNeural", "en-IN-PrabhatNeural",
    "en-SG-WayneNeural", "en-HK-SamNeural", "en-PH-JamesNeural",
    "en-GB-HollieNeural", "en-US-AriaNeural", "en-US-JennyNeural", "en-US-MichelleNeural",
    "en-US-EmmaNeural", "en-US-AvaNeural", "en-IE-EmilyNeural", "en-CA-ClaraNeural",
    "en-AU-NatashaNeural", "en-ZA-LeahNeural", "en-KE-AsiliaNeural", "en-NG-EzinneNeural",
    "fr-FR-YvesNeural", "es-ES-AlvaroNeural", "es-AR-TomasNeural", "pt-BR-AntonioNeural",
    "pt-PT-DuarteNeural", "it-IT-DiegoNeural", "de-DE-ChristophNeural", "nl-BE-ArnaudNeural",
    "pl-PL-MarekNeural", "tr-TR-AhmetNeural", "sr-RS-NicholasNeural", "hr-HR-SreckoNeural",
    "ar-EG-ShakirNeural", "ar-MA-JamalNeural",
)


def _soccer_make_unique(cast_a, cast_b):
    """Give every player, coach and fan in one match a different voice."""
    used = set()
    for cast in (cast_a, cast_b):
        for role in ("star", "star2", "coach", "fan"):
            ch = cast[role]
            key = ch.get("voice")
            v = dict(key) if isinstance(key, dict) else dict(SOCCER_VOICES.get(key) or {})
            if not v:
                ch["voice"] = None
                continue
            if v.get("voice") in used:
                for cand in _SOCCER_VOICE_POOL:
                    if cand not in used:
                        v["voice"] = cand
                        break
            used.add(v.get("voice"))
            ch["voice"] = v


def soccer_comp_phrase(comp):
    """Natural phrase for a competition name: 'in La Liga', 'in the Premier League'."""
    if not comp:
        return ""
    if comp in ("La Liga", "Serie A", "Ligue 1", "MLS", "LaLiga 2", "Serie B", "Ligue 2"):
        return f" in {comp}"
    return f" in the {comp}"


def _soccer_ordinal(n):
    try:
        n = int(n)
    except (TypeError, ValueError):
        return ""
    if 11 <= n % 100 <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _soccer_minute_number(goal):
    raw = str(goal.get("time") or "").strip().rstrip("'")
    m = re.match(r"(\d+)(?:\+(\d+))?", raw)
    if not m:
        return None
    return int(m.group(1)) + (int(m.group(2)) if m.group(2) else 0)


def _soccer_minutes_phrase(numbers):
    ords = [_soccer_ordinal(n) for n in numbers if n is not None]
    if not ords:
        return ""
    if len(ords) == 1:
        return f" in the {ords[0]} minute"
    if len(ords) == 2:
        return f" in the {ords[0]} and {ords[1]} minutes"
    return " in the " + ", ".join(ords[:-1]) + f" and {ords[-1]} minutes"


def _soccer_natural_goals(research):
    goals = research.get("goals") or []
    if not goals:
        return ""
    groups = []
    for goal in goals[:8]:
        player = str(goal.get("player") or "").strip()
        team = str(goal.get("team") or "").strip()
        if not player or not team:
            continue
        own = bool(goal.get("own_goal"))
        penalty = bool(goal.get("penalty"))
        key = (player, team, own, penalty)
        for entry in groups:
            if entry["key"] == key:
                entry["times"].append(_soccer_minute_number(goal))
                break
        else:
            groups.append({
                "key": key, "player": player, "team": team,
                "own": own, "penalty": penalty,
                "times": [_soccer_minute_number(goal)],
            })
    parts = []
    for entry in groups:
        count = len(entry["times"])
        when = _soccer_minutes_phrase(entry["times"])
        if entry["own"]:
            subject = f"{entry['team']} scored from an own goal by {entry['player']}"
        elif entry["penalty"]:
            if count == 1:
                subject = f"{entry['player']} scored a penalty for {entry['team']}"
            else:
                subject = f"{entry['player']} scored {count} penalties for {entry['team']}"
        elif count == 1:
            subject = f"{entry['player']} scored for {entry['team']}"
        elif count == 2:
            subject = f"{entry['player']} scored twice for {entry['team']}"
        elif count == 3:
            subject = f"{entry['player']} scored a hat-trick for {entry['team']}"
        else:
            subject = f"{entry['player']} scored {count} goals for {entry['team']}"
        parts.append(subject + when)
    if not parts:
        return ""
    lead = "Here's how the goals went. " if len(goals) <= 8 else f"There were {len(goals)} goals. "
    return lead + ". ".join(parts) + "."


def _soccer_natural_facts(research):
    pom = str(research.get("player_of_match") or "").strip()
    pom_team = str(research.get("player_of_match_team") or "").strip()
    rating = str(research.get("player_of_match_rating") or "").strip()
    natural_pom = ""
    if pom:
        team_part = f" for {pom_team}" if pom_team else ""
        rating_part = f" with a {rating} rating" if rating else ""
        natural_pom = f"{pom} was Player of the Match{team_part}{rating_part}."
    home = str(research.get("home_club") or research.get("home_name") or "").strip()
    away = str(research.get("away_club") or research.get("away_name") or "").strip()
    possession = research.get("possession")
    xg = research.get("xg")
    natural_stats = ""
    try:
        if possession and len(possession) >= 2:
            natural_stats = f"{home} had {possession[0]}% of the ball, and {away} had {possession[1]}%."
            if xg and len(xg) >= 2:
                natural_stats += f" Expected goals were {xg[0]} to {xg[1]}."
        elif xg and len(xg) >= 2:
            natural_stats = f"Expected goals were {xg[0]} to {xg[1]}."
    except TypeError:
        natural_stats = ""
    return natural_pom, natural_stats


def _soccer_cameo_pool(team_a, team_b):
    """Famous European players from other big clubs for crowded cameo skits."""
    excluded = {str(team_a or '').lower(), str(team_b or '').lower()}
    pool = []
    seen = set()
    for team_name, info in SOCCER_CLUB_INFO.items():
        if team_name.lower() in excluded or not info.get('big'):
            continue
        for star in info.get('stars') or ():
            if len(star) < 3:
                continue
            name, look, voice_key = star[0], star[1], star[2]
            if name.lower() in seen:
                continue
            seen.add(name.lower())
            voice = dict(SOCCER_VOICES.get(voice_key) or {})
            if not voice:
                voice = {'voice': _SOCCER_VOICE_POOL[len(pool) % len(_SOCCER_VOICE_POOL)], 'edge_rate': '+7%', 'edge_pitch': '+0Hz'}
            pool.append({
                'name': name, 'look': _soccer_player_look(name, look), 'voice': voice,
                'team': team_name, 'kit': info.get('kit') or f'{team_name} jersey',
            })
    return pool


def _soccer_ctx(match):
    ta, tb = match["team_a"], match["team_b"]
    winner, loser = match["winner"], match["loser"]
    score, comp = match["score"], match["competition"]
    research = match.get("research") if isinstance(match, dict) else None
    if not isinstance(research, dict):
        research = {}
    if winner:
        result_line = f"{winner} beat {loser}" + (f" {score}" if score else "") + soccer_comp_phrase(comp)
        result_short = f"{winner} {score} {loser}" if score else f"{winner} beat {loser}"
    else:
        result_line = f"{ta} and {tb} drew" + (f" {score}" if score else "") + soccer_comp_phrase(comp)
        result_short = f"{ta} {score} {tb}" if score else f"{ta} drew with {tb}"
    big_small = match["match_type"] == "big_small"
    big_big = match["match_type"] == "big_big"
    if big_small:
        fav, dog = match["big_team"], match["small_team"]
    else:
        fav, dog = (winner or ta), (loser or tb)
    cast_a, cast_b = _soccer_cast(ta, "a", research), _soccer_cast(tb, "b", research)
    _soccer_make_unique(cast_a, cast_b)
    fav_cast = cast_a if fav == ta else cast_b
    dog_cast = cast_a if dog == ta else cast_b
    big_cast = cast_a if match["big_team"] == ta else cast_b
    small_cast = cast_a if match["small_team"] == ta else cast_b
    draw = not winner
    fav_won = bool(winner and fav == winner)
    fav_lost = bool(loser and fav == loser)
    natural_goals = _soccer_natural_goals(research)
    natural_pom, natural_stats = _soccer_natural_facts(research)
    fallback = f"The final score is confirmed: {result_line}."
    research_hook = natural_goals or natural_stats or natural_pom or fallback
    research_fact = natural_pom or natural_stats or natural_goals or fallback
    return {
        "raw": match["raw"], "team_a": ta, "team_b": tb, "score": score, "comp": comp,
        "comp_phrase": soccer_comp_phrase(comp), "score_phrase": f" {score}" if score else "",
        "winner": winner, "loser": loser, "result_line": result_line, "result_short": result_short,
        "draw": draw, "big_small": big_small, "big_big": big_big, "match_type": match["match_type"],
        "fav": fav, "dog": dog, "fav_won": fav_won, "fav_lost": fav_lost,
        "big_team": match["big_team"], "small_team": match["small_team"],
        "fav_star": fav_cast["star"], "fav_star2": fav_cast["star2"], "fav_coach": fav_cast["coach"], "fav_fan": fav_cast["fan"],
        "dog_star": dog_cast["star"], "dog_star2": dog_cast["star2"], "dog_coach": dog_cast["coach"], "dog_fan": dog_cast["fan"],
        "big_star": big_cast["star"], "big_coach": big_cast["coach"], "big_fan": big_cast["fan"],
        "small_star": small_cast["star"], "small_coach": small_cast["coach"], "small_fan": small_cast["fan"],
        "big_won": big_small and fav_won, "big_lost": big_small and fav_lost, "big_drew": big_small and draw,
        "underdog_won": big_small and fav_lost, "underdog_drew": big_small and draw,
        "research": research, "research_hook": research_hook, "research_fact": research_fact,
        "cameo_pool": _soccer_cameo_pool(ta, tb),
    }


def _soccer_cameos(c, variant=0, count=3):
    """Pick a rotating group of famous European cameo players with unique voices."""
    pool = list(c.get('cameo_pool') or [])
    if not pool:
        return []
    v = abs(int(variant or 0))
    used_voices = set()
    for key in ('fav_star', 'fav_star2', 'dog_star', 'dog_star2', 'fav_coach', 'dog_coach'):
        voice = (c.get(key) or {}).get('voice')
        if isinstance(voice, dict) and voice.get('voice'):
            used_voices.add(voice['voice'])
    out = []
    for k in range(min(max(1, count), len(pool))):
        item = dict(pool[(v * 3 + k * 4) % len(pool)])
        voice = dict(item.get('voice') or {})
        if not voice.get('voice') or voice.get('voice') in used_voices:
            for cand in _SOCCER_VOICE_POOL:
                if cand not in used_voices:
                    voice = {'voice': cand, 'edge_rate': '+8%', 'edge_pitch': '+0Hz'}
                    break
        used_voices.add(voice.get('voice'))
        item['voice'] = voice
        out.append(item)
    return out


def _soccer_free_voices(c, count=1):
    """Extra voices (commentator, interviewer, VAR official) not used by the match cast."""
    used = set()
    for key in ("fav_star", "fav_star2", "fav_coach", "fav_fan",
                "dog_star", "dog_star2", "dog_coach", "dog_fan",
                "small_star", "small_coach", "small_fan"):
        voice = (c.get(key) or {}).get("voice")
        if isinstance(voice, dict) and voice.get("voice"):
            used.add(voice["voice"])
    out = []
    for cand in _SOCCER_VOICE_POOL:
        if len(out) >= count:
            break
        if cand in used:
            continue
        used.add(cand)
        out.append({"voice": cand, "edge_rate": "+8%", "edge_pitch": "+1Hz"})
    while len(out) < count:
        out.append({"voice": _SOCCER_VOICE_POOL[len(out) % len(_SOCCER_VOICE_POOL)],
                    "edge_rate": "+8%", "edge_pitch": "+0Hz"})
    return out


def _soccer_locker(c):
    fav, dog = c["fav"], c["dog"]
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    if c["draw"]:
        fav_line = f"{fs['name']} looked at the scoreboard and said: A draw? I wanted a winner, not a group hug!"
        dog_line = f"{ds['name']} laughed and said: A draw against {fav}? That feels like a trophy!"
        fan_line = f"{c['dog_fan']['name']} shouted: We held {fav}! Somebody frame this scoreboard!"
        fc_line = f"{fc['name']} walked in and said: {c['result_short']}. Now somebody explain why nobody wanted to win."
        dc_line = f"{dc['name']} said: We had a plan. The plan was to score one more goal. Nobody finished the job."
        duel_line = f"{fs['name']} pointed at {ds['name']} and said: Next time, somebody win it. {ds['name']} replied: You first."
        question = f"Was {c['team_a']} versus {c['team_b']} a fair draw? Tell us in the comments and follow for more football chaos!"
    elif c["fav_won"]:
        fav_line = f"{fs['name']} shouted: {c['result_short']}! Did anybody really doubt us?"
        dog_line = f"{ds['name']} said: We lost to {fav}, but at least we made them sweat for it!"
        fan_line = f"{c['dog_fan']['name']} said: We lost, but I got a selfie with {fs['name']}. Best day ever!"
        fc_line = f"{fc['name']} walked in and said: {c['result_short']}. Now somebody explain why it took so long."
        dc_line = f"{dc['name']} said: We had a plan. The plan was to score more goals than the other team. It did not work."
        duel_line = f"{fs['name']} pointed at {ds['name']} and said: Enjoy the flight home. {ds['name']} replied: Enjoy your highlight reel."
        question = f"Did {fav} deserve it, or was {dog} robbed? Tell us in the comments and follow for more football chaos!"
    else:
        fav_line = f"{fs['name']} stared at the scoreboard and said: {c['result_short']}? Somebody check that scoreboard twice!"
        dog_line = f"{ds['name']} shouted: {c['result_short']}! I am never washing this jersey again!"
        fan_line = f"{c['dog_fan']['name']} shouted: We beat {fav}! I am calling my grandmother right now!"
        fc_line = f"{fc['name']} walked in and said: {c['result_short']}. Now somebody explain the first half to me."
        dc_line = f"{dc['name']} said: We had a plan. The plan was to score more goals than them. It worked perfectly!"
        duel_line = f"{ds['name']} pointed at {fs['name']} and said: Enjoy the flight home. {fs['name']} replied: Enjoy your highlight reel."
        question = f"Did {dog} deserve it, or was {fav} robbed? Tell us in the comments and follow for more football chaos!"
    return [
        _soccer_scene(f"wide shot of a packed modern football stadium at night, giant glowing scoreboard showing {c['team_a']} versus {c['team_b']}, real human fans in the stands, photorealistic live-action sports photo", f"Stop everything! {c['result_line']}. {c['research_hook']}", "the camera pans across the roaring crowd while the scoreboard glows", None),
        _soccer_scene(f"{fs['look']} sitting on a bench in a bright locker room, holding his head or cheering, teammates in the same kit around him, photorealistic live-action photo", fav_line, "the star jumps up from the bench and points at the scoreboard while teammates react behind him", fs["voice"]),
        _soccer_scene(f"{fc['look']} standing in the locker room with a clipboard, pointing at the players, photorealistic live-action photo", fc_line, "the coach taps the clipboard and looks around while the players try not to laugh", fc["voice"]),
        _soccer_scene(f"{ds['look']} standing in a locker room in the same kit, arms crossed or celebrating, teammates behind him, photorealistic live-action photo", dog_line, "the other star throws his arms up and spins toward the camera while teammates clap", ds["voice"]),
        _soccer_scene(f"{dc['look']} standing in the locker room holding a water bottle, funny serious face, photorealistic live-action photo", dc_line, "the coach takes a slow sip of water and stares at the camera while players laugh", dc["voice"]),
        _soccer_scene(f"{c['dog_fan']['look']} standing outside the stadium holding a scarf above his head, real human fans celebrating or complaining behind him, photorealistic live-action photo", fan_line, "the fan waves the scarf wildly and jumps while other fans cheer around him", c["dog_fan"]["voice"]),
        _soccer_scene(f"wide shot of a bright football stadium tunnel with real human players and staff walking past, glowing scoreboard in the distance, photorealistic live-action photo", f"The result is official: {c['result_line']}. No replays can change it now.", "players walk past the camera while the scoreboard glows in the distance", None),
        _soccer_scene(f"{fs['look']} and {ds['look']} facing each other in a stadium tunnel, both smiling or arguing, photorealistic live-action photo", duel_line, "the two stars point at each other and laugh while staff walk past behind them", fs["voice"]),
        _soccer_scene(f"{dc['look']} holding a pizza box or a small trophy in a locker room, players in the background laughing, photorealistic live-action photo", f"{dc['name']} opened a pizza box and said: Forget the tactics. Who ordered the pepperoni?", "the coach opens the pizza box and the whole locker room leans in while the camera zooms closer", dc["voice"]),
        _soccer_scene(f"{fs['look']} and {ds['look']} standing together in a bright locker room pointing at the camera, photorealistic live-action photo", question, "both stars point at the camera and grin while the lights flash behind them", fs["voice"]),
    ]


def _soccer_press(c):
    fav, dog = c["fav"], c["dog"]
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    if c["draw"]:
        fc_line = f"{fc['name']} said: A draw is like a cold pizza. Nobody is happy, but everybody eats it."
        dc_line = f"{dc['name']} said: We held {fav}. I am putting this result on my business card."
        fs_line = f"{fs['name']} said: We had chances. I had chances. The post is now my enemy."
        ds_line = f"{ds['name']} said: {c['result_short']}. Read it again. Slowly."
        tactics_line = f"{fc['name']} said: The tactics were fine. Both teams just forgot how to finish."
    elif c["fav_won"]:
        fc_line = f"{fc['name']} said: {c['result_short']}. We were calm, professional, and only panicked a little."
        dc_line = f"{dc['name']} said: We lost to {fav}, but our bus had air conditioning. Small wins."
        fs_line = f"{fs['name']} said: I told the lads we would win. Then I hid behind the goalkeeper until we did."
        ds_line = f"{ds['name']} said: We gave everything. They gave everything plus a better bench."
        tactics_line = f"{fc['name']} said: The tactics were fine. The ball finally listened to me."
    else:
        fc_line = f"{fc['name']} said: {c['result_short']}. I have already asked the referee to check the scoreboard."
        dc_line = f"{dc['name']} said: We beat {fav}! I am not dreaming. Somebody pinch the referee."
        fs_line = f"{fs['name']} said: We lost to {dog}? I thought this was a friendly. Nobody told me."
        ds_line = f"{ds['name']} said: {c['result_short']}. I will be signing autographs until midnight."
        tactics_line = f"{fc['name']} said: The tactics were fine. The ball just refused to listen to me."
    return [
        _soccer_scene(f"wide shot of a bright football press conference room with a table and microphones, real human reporters sitting in front, cameras flashing, photorealistic live-action photo", f"Press conference time! {c['result_line']}. {c['research_hook']} Let us hear the excuses.", "the camera pans across the flashing cameras and the empty chairs", None),
        _soccer_scene(f"{fc['look']} sitting at a press conference table with microphones, funny serious face, photorealistic live-action photo", fc_line, "the coach leans into the microphone and taps it twice while reporters laugh", fc["voice"]),
        _soccer_scene(f"{dc['look']} sitting at the same press table with microphones, smiling or shocked, photorealistic live-action photo", dc_line, "the other coach adjusts his tie and points at the microphone", dc["voice"]),
        _soccer_scene(f"{fs['look']} sitting at a press table with a microphone, smiling or holding his head, photorealistic live-action photo", fs_line, "the star leans back in his chair and shrugs at the reporters", fs["voice"]),
        _soccer_scene(f"{ds['look']} sitting at a press table with a microphone, laughing or serious, photorealistic live-action photo", ds_line, "the other star nods slowly and taps the table while cameras flash", ds["voice"]),
        _soccer_scene(f"a real human reporter in a suit holding a microphone and a notebook in the press room, raising a hand, photorealistic live-action photo", f"One reporter raised a hand and asked: {c['team_a']} versus {c['team_b']} finished {c['score'] or 'with a result'}. What happened to the tactics?", "the reporter stands up and pushes the microphone toward the coaches", None),
        _soccer_scene(f"{fc['look']} leaning toward the microphone and pointing at a tactics board, photorealistic live-action photo", tactics_line, "the coach points at the tactics board and draws a big circle around the goal", fc["voice"]),
        _soccer_scene(f"{dc['look']} holding up a piece of paper and smiling at the press table, photorealistic live-action photo", f"{dc['name']} said: I wrote the score on my team sheet before the match. I just wrote it in invisible ink.", "the coach holds up the blank paper and turns it around for the cameras", dc["voice"]),
        _soccer_scene(f"{fs['look']} and {ds['look']} sitting next to each other at the press table, both laughing, microphones in front, photorealistic live-action photo", f"{fs['name']} whispered to {ds['name']}: Next time, let us just play rock paper scissors.", "the two stars lean together and laugh while the cameras keep flashing", fs["voice"]),
        _soccer_scene(f"{fc['look']} and {dc['look']} standing together at the press table pointing at the camera, photorealistic live-action photo", f"Who was right about {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football comedy!", "both coaches point at the camera while the reporters clap and laugh", fc["voice"]),
    ]


def _soccer_fan(c):
    fav, dog = c["fav"], c["dog"]
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    if c["draw"]:
        fav_fan_line = f"{c['fav_fan']['name']} said: A draw with {dog}? I came here to celebrate, not to share points!"
        dog_fan_line = f"{c['dog_fan']['name']} said: We held {fav}! I am buying a lottery ticket tonight!"
        fs_street_line = f"{fs['name']} walked past and said: {c['result_short']}. A point each. I am trying to look humble."
        ds_street_line = f"{ds['name']} shouted back: {c['result_short']}! About right, I guess!"
        fc_bus_line = f"{fc['name']} told the fans: We will watch the video, fix the mistakes, and pretend this never happened."
        dc_bus_line = f"{dc['name']} told the fans: {c['result_short']}. I am framing the team sheet and hanging it in my kitchen."
        fan_duel_line = f"{c['dog_fan']['name']} pointed at {c['fav_fan']['name']} and said: Scoreboard! {c['result_short']}! {c['fav_fan']['name']} replied: That is not even a win!"
    elif c["fav_won"]:
        fav_fan_line = f"{c['fav_fan']['name']} said: {c['result_short']}! I knew it. I absolutely knew it after the first goal."
        dog_fan_line = f"{c['dog_fan']['name']} said: We lost to {fav}, but the hot dogs were amazing. Ten out of ten."
        fs_street_line = f"{fs['name']} walked past and said: {c['result_short']}. Keep the noise down, I am trying to look humble."
        ds_street_line = f"{ds['name']} walked past and said: {c['result_short']}. Please delete this memory!"
        fc_bus_line = f"{fc['name']} told the fans: We will watch the video, enjoy the good parts, and forget the mistakes."
        dc_bus_line = f"{dc['name']} told the fans: We lost, but the bus had air conditioning. Small wins."
        fan_duel_line = f"{c['fav_fan']['name']} pointed at {c['dog_fan']['name']} and said: Scoreboard! {c['result_short']}! {c['dog_fan']['name']} replied: Enjoy it before the next match."
    else:
        fav_fan_line = f"{c['fav_fan']['name']} said: {c['result_short']}? I am turning off my phone and moving to the countryside."
        dog_fan_line = f"{c['dog_fan']['name']} said: We beat {fav}! Somebody tell my boss I am not coming in tomorrow!"
        fs_street_line = f"{fs['name']} walked past quietly. One fan shouted: Rough night, {fs['name']}! The star just kept walking."
        ds_street_line = f"{ds['name']} shouted back: {c['result_short']}! Remember this day forever!"
        fc_bus_line = f"{fc['name']} told the fans: We will watch the video, fix the mistakes, and pretend this never happened."
        dc_bus_line = f"{dc['name']} told the fans: {c['result_short']}. I am framing the team sheet and hanging it in my kitchen."
        fan_duel_line = f"{c['dog_fan']['name']} pointed at {c['fav_fan']['name']} and said: Scoreboard! {c['fav_fan']['name']} replied: Enjoy it before the next match."
    return [
        _soccer_scene(f"busy real human city street outside a football stadium after a match, fans in {c['team_a']} and {c['team_b']} scarves walking and talking, evening lights, photorealistic live-action photo", f"Outside the stadium, everyone is talking about one result: {c['result_line']}. {c['research_hook']}", "the camera moves through the crowd while fans wave scarves and cheer", None),
        _soccer_scene(f"{c['fav_fan']['look']} standing on a busy street holding a scarf and a phone, talking to the camera, fans behind, photorealistic live-action photo", fav_fan_line, "the fan waves the scarf and points at the phone screen while friends laugh", c["fav_fan"]["voice"]),
        _soccer_scene(f"{c['dog_fan']['look']} standing on the same street holding a scarf and a drink, smiling or complaining, photorealistic live-action photo", dog_fan_line, "the other fan raises the drink and laughs while fans around him cheer", c["dog_fan"]["voice"]),
        _soccer_scene(f"{fs['look']} walking past real human fans on a stadium street, fans reaching out and cheering, photorealistic live-action photo", fs_street_line, "the star waves at the fans and tries to keep a straight face while they cheer", fs["voice"]),
        _soccer_scene(f"{ds['look']} walking past real human fans on a stadium street, smiling and pointing at them, photorealistic live-action photo", ds_street_line, "the other star points at the fans and pumps his fist while they jump", ds["voice"]),
        _soccer_scene(f"{fc['look']} standing near a team bus outside the stadium talking to fans, photorealistic live-action photo", fc_bus_line, "the coach nods at the fans and quickly steps onto the team bus", fc["voice"]),
        _soccer_scene(f"{dc['look']} standing near the other team bus waving at fans, photorealistic live-action photo", dc_bus_line, "the other coach waves both hands and laughs while fans cheer", dc["voice"]),
        _soccer_scene(f"{c['fav_fan']['look']} and {c['dog_fan']['look']} arguing and laughing on a busy street, pointing at each other, photorealistic live-action photo", fan_duel_line, "the two fans point at each other and laugh while people walk past", c["dog_fan"]["voice"]),
        _soccer_scene(f"wide shot of a glowing football stadium at night with real human fans leaving and celebrating outside, photorealistic live-action photo", f"One more time for the people at home: {c['result_line']}. That is the official result.", "the camera rises above the crowd while the stadium lights shine", None),
        _soccer_scene(f"{c['fav_fan']['look']} and {c['dog_fan']['look']} standing together pointing at the camera, photorealistic live-action photo", f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football fun!", "both fans point at the camera and laugh while the stadium glows behind them", c["fav_fan"]["voice"]),
    ]


def _soccer_commentary(c):
    fav, dog = c["fav"], c["dog"]
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    if c["draw"]:
        fs_line = f"{fs['name']} said: A draw? I wanted three points, not a friendship bracelet."
        ds_line = f"{ds['name']} said: We held {fav}! Somebody give the goalkeeper a medal and a cake."
        fc_line = f"{fc['name']} said: We dominated the game. The scoreboard did not watch the same match."
        dc_line = f"{dc['name']} said: A point against {fav}? I will take it and run."
    elif c["fav_won"]:
        fs_line = f"{fs['name']} said: {c['result_short']}. We made it look easy, right until the last ten minutes."
        ds_line = f"{ds['name']} said: We lost to {fav}, but I won the race to the dressing room."
        fc_line = f"{fc['name']} said: The players followed the plan. The plan was mostly pass to {fs['name']}."
        dc_line = f"{dc['name']} said: We gave {fav} a scare. A small scare. A very polite scare."
    else:
        fs_line = f"{fs['name']} said: {c['result_short']}? I am going to need a very long nap."
        ds_line = f"{ds['name']} said: {c['result_short']}! I have waited my whole life for this scoreline."
        fc_line = f"{fc['name']} said: We lost to {dog}. I have already called a meeting about calling a meeting."
        dc_line = f"{dc['name']} said: We beat {fav}! Somebody check if the stadium is still standing."
    if c["draw"] or c["winner"] == c["small_team"]:
        small_fan_line = f"{c['small_fan']['name']} said: {c['result_short']}. I am never taking this scarf off again!"
    else:
        small_fan_line = f"{c['small_fan']['name']} said: {c['result_short']}. I am keeping this scarf on, but I am not happy about it."
    if c["draw"]:
        studio_duel_line = f"{fs['name']} said: {c['result_short']}. {ds['name']} said: A fair draw, I guess."
    elif c["fav_won"]:
        studio_duel_line = f"{fs['name']} said: {c['result_short']}. {ds['name']} said: Enjoy it while it lasts."
    else:
        studio_duel_line = f"{ds['name']} said: {c['result_short']}. {fs['name']} said: Enjoy it while it lasts."
    return [
        _soccer_scene(f"wide shot of a bright football TV studio with a big glowing screen showing {c['team_a']} versus {c['team_b']}, real human pundits at a desk, photorealistic live-action photo", f"Welcome to the football show! Today's big result: {c['result_line']}.", "the camera sweeps across the studio desk while the big screen glows", None),
        _soccer_scene(f"close-up of a glowing football tactics screen with {c['team_a']} and {c['team_b']} badges and a bright scoreboard, studio lights, photorealistic live-action photo", f"{c['result_short']}! Say it again for the fans in the back. {c['result_line']}!", "the screen flashes and the camera zooms in on the scoreboard", None),
        _soccer_scene(f"{fs['look']} sitting in a bright locker room or studio, reacting to the result, photorealistic live-action photo", fs_line, "the star shakes his head and laughs while pointing at the screen", fs["voice"]),
        _soccer_scene(f"{ds['look']} sitting in a bright locker room or studio, reacting to the result, photorealistic live-action photo", ds_line, "the other star claps his hands and points at the camera", ds["voice"]),
        _soccer_scene(f"{fc['look']} standing in front of a tactics board in a locker room, photorealistic live-action photo", fc_line, "the coach taps the tactics board and shrugs at the camera", fc["voice"]),
        _soccer_scene(f"{dc['look']} standing in front of a tactics board in a locker room, photorealistic live-action photo", dc_line, "the other coach draws a big smiley face on the tactics board", dc["voice"]),
        _soccer_scene(f"{c['small_fan']['look']} standing outside the stadium holding a scarf above his head, photorealistic live-action photo", small_fan_line, "the fan spins the scarf above his head and jumps while friends cheer", c["small_fan"]["voice"]),
        _soccer_scene(f"close-up of a glowing scoreboard in a football studio showing {c['team_a']} versus {c['team_b']}, studio lights, photorealistic live-action photo", f"Here is the only stat that matters today: {c['result_line']}. {c['research_fact']}", "the camera zooms slowly into the glowing scoreboard", None),
        _soccer_scene(f"{fs['look']} and {ds['look']} standing together in a bright studio pointing at the camera, photorealistic live-action photo", studio_duel_line, "the two stars point at each other and laugh while the studio lights flash", fs["voice"]),
        _soccer_scene(f"{fs['look']} and {ds['look']} standing in front of a big glowing screen pointing at the camera, photorealistic live-action photo", f"Who was the best player in {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football comedy!", "both stars point at the camera and grin while the screen glows behind them", ds["voice"]),
    ]


def _soccer_tunnel(c):
    fav, dog = c["fav"], c["dog"]
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    if c["draw"]:
        fs_line = f"{fs['name']} said: A draw? I wanted a winner, not a handshake club."
        ds_line = f"{ds['name']} said: We held {fav}! I am going to tell this story at every birthday party."
        fc_line = f"{fc['name']} said: We had chances. The goal was shy today."
        dc_line = f"{dc['name']} said: A point against {fav}? I will take it and frame it."
    elif c["fav_won"]:
        fs_line = f"{fs['name']} said: {c['result_short']}. We were brilliant, obviously."
        ds_line = f"{ds['name']} said: We lost to {fav}, but I got their shirt after the match."
        fc_line = f"{fc['name']} said: {c['result_short']}. Now nobody touch the tactics board."
        dc_line = f"{dc['name']} said: We lost, but the bus is air conditioned. Small wins."
    else:
        fs_line = f"{fs['name']} said: {c['result_short']}? I am going to need a very long nap."
        ds_line = f"{ds['name']} said: {c['result_short']}! I am never washing this jersey again!"
        fc_line = f"{fc['name']} said: We lost to {dog}. I have already called a meeting about calling a meeting."
        dc_line = f"{dc['name']} said: We beat {fav}! Somebody check if the stadium is still standing."
    if c["draw"] or c["winner"] == c["small_team"]:
        small_fan_line = f"{c['small_fan']['name']} shouted: {c['result_short']}! I am never taking this scarf off again!"
    else:
        small_fan_line = f"{c['small_fan']['name']} shouted: {c['result_short']}! Next time, please!"
    if c["draw"] or c["fav_won"]:
        referee_duel_line = f"{fs['name']} said: {c['result_short']}. {ds['name']} said: Next time, we bring a better referee."
    else:
        referee_duel_line = f"{ds['name']} said: {c['result_short']}. {fs['name']} said: Next time, we bring a better referee."
    if c["draw"]:
        question = f"Was {c['team_a']} versus {c['team_b']} a fair draw? Tell us in the comments and follow for more football chaos!"
    else:
        question = f"Did {c['winner']} deserve it, or was {c['loser']} robbed? Tell us in the comments and follow for more football chaos!"
    return [
        _soccer_scene(f"wide shot of a bright football stadium tunnel with real human players and staff walking toward the pitch, glowing lights, photorealistic live-action photo", f"In the tunnel after the match, one result is on every phone: {c['result_line']}.", "the camera follows players walking down the tunnel while staff check their phones", None),
        _soccer_scene(f"{fs['look']} walking down a bright stadium tunnel, smiling or shocked, teammates behind him, photorealistic live-action photo", fs_line, "the star stops in the tunnel and turns to the camera while teammates walk past", fs["voice"]),
        _soccer_scene(f"{ds['look']} walking down a bright stadium tunnel, smiling or shocked, teammates behind him, photorealistic live-action photo", ds_line, "the other star stops and points at the camera while teammates laugh", ds["voice"]),
        _soccer_scene(f"{fc['look']} walking down a stadium tunnel holding a clipboard, photorealistic live-action photo", fc_line, "the coach taps the clipboard against his hand and keeps walking", fc["voice"]),
        _soccer_scene(f"{dc['look']} walking down a stadium tunnel holding a water bottle, photorealistic live-action photo", dc_line, "the other coach takes a sip and nods at the camera", dc["voice"]),
        _soccer_scene(f"{c['small_fan']['look']} standing outside the stadium tunnel holding a scarf, photorealistic live-action photo", small_fan_line, "the fan spins the scarf above his head while friends cheer", c["small_fan"]["voice"]),
        _soccer_scene(f"{fs['look']} and {ds['look']} facing each other in a bright stadium tunnel, both smiling, photorealistic live-action photo", referee_duel_line, "the two stars point at each other and laugh while staff walk past", fs["voice"]),
        _soccer_scene(f"wide shot of a glowing football stadium scoreboard at night showing {c['team_a']} versus {c['team_b']}, real human fans in the stands, photorealistic live-action photo", f"The official result: {c['result_line']}. {c['research_fact']}", "the camera pans from the scoreboard down to the cheering crowd", None),
        _soccer_scene(f"{dc['look']} holding a pizza box in a stadium tunnel, players in the background laughing, photorealistic live-action photo", f"{dc['name']} opened a pizza box and said: Forget the tactics. Who ordered the pepperoni?", "the coach opens the pizza box and the players crowd around him", dc["voice"]),
        _soccer_scene(f"{fs['look']} and {ds['look']} standing together in a stadium tunnel pointing at the camera, photorealistic live-action photo", question, "both stars point at the camera and grin while the tunnel lights shine", fs["voice"]),
    ]


def _soccer_cast_short(who):
    return str(who.get('look') or who.get('name') or '').replace(', photorealistic live-action photo', '')


def _soccer_chaos_locker(c, variant=0):
    """Crowded European locker-room chaos skit with many famous players."""
    fav, dog = c['fav'], c['dog']
    fs, fs2, fc = c['fav_star'], c['fav_star2'], c['fav_coach']
    ds, ds2, dc = c['dog_star'], c['dog_star2'], c['dog_coach']
    cameos = _soccer_cameos(c, variant, 4)
    c1 = cameos[0] if len(cameos) > 0 else fs2
    c2 = cameos[1] if len(cameos) > 1 else ds2
    c3 = cameos[2] if len(cameos) > 2 else fs
    c4 = cameos[3] if len(cameos) > 3 else ds
    lk = _soccer_cast_short
    rs = c['result_short']
    if c['draw']:
        star_react = f"{fs['name']} looked at the scoreboard and said: A draw? I wanted a win, not a group hug!"
        dog_react = f"{ds['name']} laughed and said: A draw against {fav}? That feels like a trophy!"
    elif c['fav_won']:
        star_react = f"{fs['name']} shouted: {rs}! Did anybody really doubt us?"
        dog_react = f"{ds['name']} said: We lost to {fav}, but at least we made them sweat!"
    else:
        star_react = f"{fs['name']} stared at the scoreboard and said: {rs}? Somebody check that scoreboard twice!"
        dog_react = f"{ds['name']} shouted: {rs}! I am never washing this jersey again!"
    return [
        _soccer_scene(f"wild crowded European football locker room, {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(c1)} and {lk(c4)} in club kits standing together in front of a glowing screen showing {c['team_a']} versus {c['team_b']}, real human teammates and coaches behind them, camera flashes, photorealistic live-action photo",
                     f"Locker room chaos! {c['result_line']}. {c['research_hook']} The whole squad is still shouting!", "the whole crowd of players jumps up and points at the glowing screen while camera flashes go off", fs['voice']),
        _soccer_scene(f"{lk(fs)} and {lk(c1)} standing face to face in the middle of a packed locker room, laughing and pointing at each other, other real human players in kits around them, photorealistic live-action photo",
                     star_react, f"{fs['name']} throws both arms up and spins around while {c1['name']} claps and laughs", fs['voice']),
        _soccer_scene(f"{lk(ds)} and {lk(c2)} sitting on a bench in the crowded locker room with towels around their necks, {lk(ds2)} and {lk(fs2)} behind them making funny faces, photorealistic live-action photo",
                     dog_react, f"{ds['name']} jumps off the bench and points at the camera while {c1['name']} shakes his head laughing", ds['voice']),
        _soccer_scene(f"{lk(fc)} and {lk(dc)} standing in the crowded locker room holding a clipboard and a water bottle, {lk(fs2)}, {lk(ds2)} and {lk(c3)} arguing behind them, photorealistic live-action photo",
                     f"{fc['name']} said: {rs}. Now somebody explain the tactics before I lose my voice. {dc['name']} replied: I was watching the pizza.", "the two coaches point at the tactics board while the players behind them argue and wave their arms", fc['voice']),
        _soccer_scene(f"real human football players {lk(fs2)}, {lk(ds2)}, {lk(c3)} and {lk(c4)} dancing and singing in the middle of a crowded locker room, {lk(c1)} holding a phone like a microphone, jerseys and boots flying, photorealistic live-action photo",
                     f"{fs2['name']} grabbed the phone and shouted: Who is the real star of {c['team_a']} versus {c['team_b']}? {c3['name']} said: Me, obviously!", f"{fs2['name']} sings into the phone while {c3['name']} poses and the other players clap and stomp", fs2['voice']),
        _soccer_scene(f"a real human football coach in a dark suit standing in the crowded locker room holding a pizza box, {lk(fs)}, {lk(ds)} and {lk(c1)} leaning in with wide eyes, more real human players in kits around them, photorealistic live-action photo",
                     f"{fc['name']} opened the pizza box and said: Forget the tactics. Who ordered the pepperoni? {c['research_fact']}", "the coach lifts the pizza box lid and the whole group of players leans in while the camera zooms closer", fc['voice']),
        _soccer_scene(f"real human players {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)}, {lk(c2)} and {lk(c4)} in club kits standing together in a big huddle in the locker room with arms around each other, laughing, {rs} on the screen behind, photorealistic live-action photo",
                     f"{c['result_line']}! {ds['name']} shouted: Next match, we go again! {fs['name']} said: Only if you bring pizza.", "the whole huddle jumps together and roars while the big screen glows behind them", fs['voice']),
        _soccer_scene(f"real human football players {lk(fs)}, {lk(ds)}, {lk(c1)}, {lk(c2)}, {lk(c3)} and {lk(c4)} in club kits standing together pointing at the camera, big glowing scoreboard showing {c['team_a']} versus {c['team_b']} behind them, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more European football chaos!", "all the players point at the camera and laugh while the scoreboard shines behind them", ds['voice']),
    ]


def _soccer_chaos_press(c, variant=0):
    """Crowded press-room skit with match stars and famous European cameos."""
    fs, fs2, fc = c['fav_star'], c['fav_star2'], c['fav_coach']
    ds, ds2, dc = c['dog_star'], c['dog_star2'], c['dog_coach']
    cameos = _soccer_cameos(c, variant, 4)
    c1 = cameos[0] if len(cameos) > 0 else fs2
    c2 = cameos[1] if len(cameos) > 1 else ds2
    c3 = cameos[2] if len(cameos) > 2 else ds
    c4 = cameos[3] if len(cameos) > 3 else fs2
    lk = _soccer_cast_short
    rs, rl = c['result_short'], c['result_line']
    if c['draw']:
        react = f"{fs['name']} said: A draw is like cold pizza. Nobody is happy, but everybody eats it."
    elif c['fav_won']:
        react = f"{fs['name']} said: {rs}! I told the lads we would win, then I hid behind the goalkeeper."
    else:
        react = f"{fs['name']} said: {rs}? I thought this was a friendly. Nobody told me."
    return [
        _soccer_scene(f"packed European football press conference room, {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)}, {lk(c2)} and {lk(c4)} sitting together behind a long table full of microphones, {lk(fc)} and {lk(dc)} beside them, real human reporters and flashing cameras in front, photorealistic live-action photo",
                     f"Press room chaos! {rl}. {c['research_hook']} Nobody in Europe expected this room to be so loud!", "the whole row of stars leans toward the microphones while cameras flash and reporters shout questions", fc['voice']),
        _soccer_scene(f"{lk(fs)} and {lk(ds)} leaning across a press table pointing at each other, microphones shaking, {lk(fs2)} and {lk(ds2)} laughing behind them, photorealistic live-action photo",
                     react, f"{fs['name']} taps the microphone twice while {ds['name']} folds his arms and grins at the cameras", fs['voice']),
        _soccer_scene(f"{lk(c1)} and {lk(c2)} standing in front of a glowing tactics screen in the press room holding phones, {lk(c3)} and other real human players watching behind them, photorealistic live-action photo",
                     f"{c1['name']} held up his phone and said: Look at this replay! {c2['name']} replied: Delete that before my coach sees it!", f"{c1['name']} turns the phone toward the cameras while {c2['name']} tries to grab it and the other players laugh", c1['voice']),
        _soccer_scene(f"{lk(fc)} standing at the press table holding a pizza box and a clipboard, {lk(dc)} beside him with a water bottle, {lk(fs)}, {lk(ds)} and {lk(c3)} laughing behind them, photorealistic live-action photo",
                     f"{fc['name']} said: The tactics were fine. The pizza just arrived late. {c['research_fact']}", "the coach opens the pizza box on the press table while the other coach shakes his head and the players lean in", fc['voice']),
        _soccer_scene(f"{lk(fs2)} and {lk(ds2)} sitting in front of microphones holding up a small golden trophy between them, {lk(c1)}, {lk(c2)} and {lk(c4)} clapping behind, press room, photorealistic live-action photo",
                     f"{fs2['name']} said: We are sharing the trophy. {ds2['name']} said: Only until the next match.", f"{fs2['name']} and {ds2['name']} pull the trophy from side to side while the others laugh", fs2['voice']),
        _soccer_scene(f"real human football stars {lk(fs)}, {lk(ds)}, {lk(c1)}, {lk(c2)}, {lk(c3)} and {lk(c4)} crowded together taking a funny group selfie in the press room, keyboards and microphones on the table, cameras flashing, photorealistic live-action photo",
                     f"{c3['name']} shouted: Say cheese for the fans! {ds['name']} said: Only if I stand in front.", "all the players squeeze together for a selfie and make funny faces while the cameras flash", c3['voice']),
        _soccer_scene(f"real human players {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)} and {lk(c2)} in club kits holding up a giant white scoreboard card reading {rs} in the press room, photorealistic live-action photo",
                     f"The official result: {rl}. {fs['name']} said: Put that score on the wall! {ds['name']} said: Put it in the bin!", "the players lift the big scoreboard card together and cheer while the cameras flash", ds['voice']),
        _soccer_scene(f"crowd of real human football players {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)}, {lk(c2)}, {lk(c3)} and {lk(c4)} in club kits pointing at the camera in the press room, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more European football chaos!", "all the players point at the camera in turn and laugh while the lights flash", fs['voice']),
    ]


def _soccer_chaos_tunnel(c, variant=0):
    """Crowded stadium tunnel and team bus chaos with many European stars."""
    fs, fs2, fc = c['fav_star'], c['fav_star2'], c['fav_coach']
    ds, ds2, dc = c['dog_star'], c['dog_star2'], c['dog_coach']
    cameos = _soccer_cameos(c, variant, 4)
    c1 = cameos[0] if len(cameos) > 0 else fs2
    c2 = cameos[1] if len(cameos) > 1 else ds2
    c3 = cameos[2] if len(cameos) > 2 else fs
    c4 = cameos[3] if len(cameos) > 3 else ds
    lk = _soccer_cast_short
    rs, rl = c['result_short'], c['result_line']
    if c['draw']:
        react_line = f"{fs['name']} said: A draw? I wanted a winner, not a handshake club. {ds['name']} replied: I will take it!"
    elif c['fav_won']:
        react_line = f"{fs['name']} shouted: {rs}! We made it look easy! {ds['name']} said: We made it look painful."
    else:
        react_line = f"{ds['name']} shouted: {rs}! I am never washing this jersey again! {fs['name']} said: I need a very long nap."
    return [
        _soccer_scene(f"crowded bright football stadium tunnel, {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)}, {lk(c2)}, {lk(c3)} and {lk(c4)} in club kits walking toward the pitch together, staff and fans behind them, photorealistic live-action photo",
                     f"Chaos in the tunnel! {rl}. {c['research_hook']} Look at this crowd of stars!", "the whole group of players walks forward while pointing at each other and laughing", fs['voice']),
        _soccer_scene(f"{lk(fs)}, {lk(ds)} and {lk(c1)} standing close together in the stadium tunnel, laughing and pointing at each other, {lk(fs2)} and {lk(ds2)} behind them, photorealistic live-action photo",
                     react_line, f"{fs['name']} stops and points at the camera while {ds['name']} shakes his head and {c1['name']} laughs", fs['voice']),
        _soccer_scene(f"{lk(c2)} and {lk(ds2)} standing outside the stadium near a team bus with real human fans in club scarves, {lk(c3)} taking a selfie with the fans behind them, photorealistic live-action photo",
                     f"{ds2['name']} said: {rs} is going on my phone wallpaper! {c2['name']} said: Send it to me!", f"{ds2['name']} lifts his phone for a selfie while {c2['name']} and the fans cheer behind him", ds2['voice']),
        _soccer_scene(f"{lk(fc)} and {lk(dc)} standing at the door of a team bus holding a clipboard and a pizza box, {lk(fs)}, {lk(ds)}, {lk(c1)} and {lk(c3)} crowding behind them, photorealistic live-action photo",
                     f"{fc['name']} said: Next time, we score first. {dc['name']} said: Next time, we bring a bigger pizza. {c['research_fact']}", "the coaches argue in front of the bus while the players lean around them and grab pizza slices", dc['voice']),
        _soccer_scene(f"{lk(fs2)}, {lk(ds2)}, {lk(c1)}, {lk(c2)} and {lk(c4)} recreating the biggest moment of {c['team_a']} versus {c['team_b']} on the stadium tunnel floor with a football, funny dramatic poses, teammates cheering, photorealistic live-action photo",
                     f"{fs2['name']} reenacted the whole match in the tunnel. {c2['name']} said: That is not how it happened! {fs2['name']} said: In my version it is.", "the players act out a dramatic slow-motion goal celebration while the others laugh and film on phones", fs2['voice']),
        _soccer_scene(f"a big group of real human football players {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)}, {lk(c2)} and {lk(c3)} in club kits dancing outside the stadium with fans waving scarves, team buses behind, photorealistic live-action photo",
                     f"{rl}! {fs['name']} started a dance circle outside the stadium and even the fans joined in.", "the whole crowd of players and fans jumps together while scarves wave and phones film the dance circle", fs['voice']),
        _soccer_scene(f"real human football players {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)}, {lk(c2)} and {lk(c3)} crowded together taking a team selfie in front of a glowing stadium scoreboard showing {c['team_a']} versus {c['team_b']}, photorealistic live-action photo",
                     f"{ds['name']} said: One photo before we go home! {fs['name']} said: Make sure the scoreboard is in the picture!", "all the players squeeze together for a selfie while the big glowing scoreboard shines behind them", ds['voice']),
        _soccer_scene(f"real human players {lk(fs)}, {lk(ds)}, {lk(c1)}, {lk(c2)}, {lk(c3)} and {lk(c4)} in club kits standing together in the stadium tunnel pointing at the camera, bright stadium lights behind, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more European football chaos!", "the players point at the camera and laugh while stadium lights flash behind them", fs['voice']),
    ]


def _soccer_chaos_pitch(c, variant=0):
    """Post-match pitch party skit with many star players and fans."""
    fs, fs2, fc = c['fav_star'], c['fav_star2'], c['fav_coach']
    ds, ds2, dc = c['dog_star'], c['dog_star2'], c['dog_coach']
    cameos = _soccer_cameos(c, variant, 4)
    c1 = cameos[0] if len(cameos) > 0 else fs2
    c2 = cameos[1] if len(cameos) > 1 else ds2
    c3 = cameos[2] if len(cameos) > 2 else fs
    c4 = cameos[3] if len(cameos) > 3 else ds
    lk = _soccer_cast_short
    rs, rl = c['result_short'], c['result_line']
    if c['draw']:
        pitch_line = f"{fs['name']} said: A draw? Somebody check the script! {ds['name']} said: I will take the point!"
    elif c['fav_won']:
        pitch_line = f"{fs['name']} shouted: {rs}! This is our night! {ds['name']} said: Enjoy it before the next match."
    else:
        pitch_line = f"{ds['name']} shouted: {rs}! Best night ever! {fs['name']} said: I am going home to sleep."
    return [
        _soccer_scene(f"packed football stadium at night after the final whistle, {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)}, {lk(c2)} and {lk(c4)} in club kits running onto the pitch through a wall of real human fans with scarves and flags, floodlights shining, photorealistic live-action photo",
                     f"Pitch chaos! {rl}. {c['research_hook']} The whole stadium is still singing!", "the group of stars sprints onto the pitch while the crowd roars and flags wave", fs['voice']),
        _soccer_scene(f"{lk(fs)} and {lk(ds)} facing each other on the pitch with a football between them, smiling and pointing, {lk(fs2)}, {lk(ds2)} and {lk(c1)} laughing behind them, packed stadium, photorealistic live-action photo",
                     pitch_line, f"{fs['name']} puts his arm around {ds['name']} while the other players clap and the crowd cheers", fs['voice']),
        _soccer_scene(f"{lk(fs2)}, {lk(ds2)}, {lk(c1)} and {lk(c4)} sliding on their knees across the wet pitch in celebration, real human teammates and fans jumping behind them, floodlights, photorealistic live-action photo",
                     f"{fs2['name']} slid across the pitch and shouted: {rs}! {c1['name']} shouted: Again!", f"{fs2['name']}, {ds2['name']} and {c1['name']} slide across the pitch while teammates run after them", fs2['voice']),
        _soccer_scene(f"{lk(fc)} and {lk(dc)} standing on the edge of the pitch with a clipboard and a water bottle, {lk(fs)}, {lk(ds)} and {lk(c2)} talking around them, real human fans behind, photorealistic live-action photo",
                     f"{fc['name']} said: I told you we had a plan. {dc['name']} said: My plan was pizza. {c['research_fact']}", "the two coaches shake hands and then point at the celebrating players while the crowd cheers", fc['voice']),
        _soccer_scene(f"{lk(c2)} and {lk(c3)} standing on the pitch holding a microphone and interviewing {lk(fs)} and {lk(ds)}, real human fans and players cheering behind them, photorealistic live-action photo",
                     f"{c2['name']} asked: Who was the best player tonight? {fs['name']} and {ds['name']} both pointed at themselves!", f"{c2['name']} holds the microphone between the two stars while they point at themselves and laugh", c2['voice']),
        _soccer_scene(f"big group of real human football stars {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)}, {lk(c2)}, {lk(c3)} and {lk(c4)} in club kits posing for a group photo on the pitch with the stadium scoreboard showing {rs}, photorealistic live-action photo",
                     f"{rl}! {c3['name']} shouted: Everybody look at the camera! {fs2['name']} said: Only if the scoreboard is in the photo!", "the whole group poses and jumps together for a photo while the big scoreboard glows behind them", c3['voice']),
        _soccer_scene(f"crowd of real human players {lk(fs)}, {lk(fs2)}, {lk(ds)}, {lk(ds2)}, {lk(c1)} and {lk(c2)} in club kits doing a wave with real human fans in the packed stadium at night, photorealistic live-action photo",
                     f"{ds['name']} started a stadium wave with the fans. Even {fs['name']} joined in!", "the players raise their arms with the fans while the wave circles the stadium and the lights shine", ds['voice']),
        _soccer_scene(f"real human football players {lk(fs)}, {lk(ds)}, {lk(c1)}, {lk(c2)}, {lk(c3)} and {lk(c4)} in club kits standing on the pitch pointing at the camera, packed stadium lights behind, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more European football chaos!", "the players point at the camera and grin while stadium lights flash behind them", fs['voice']),
    ]


def _soccer_var_room(c, variant=0):
    """VAR room skit: officials check the big decision on many screens."""
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    var1, var2 = _soccer_free_voices(c, 2)
    if c["draw"]:
        star_line = f"{fs['name']} ran into the VAR room and said: A draw? Check the goal, check the line, check everything!"
        dog_line = f"{ds['name']} said: I checked it three times. {rs}. It is still a draw."
        fc_line = f"{fc['name']} shouted at the monitor: That was a goal! {rl}! I have the replay in my pocket!"
        dc_line = f"{dc['name']} said: The referee said {rs}. I am not arguing. I am only crying a little."
    elif c["fav_won"]:
        star_line = f"{fs['name']} said: {rs}! Check it again, VAR. Take your time. I am enjoying this."
        dog_line = f"{ds['name']} said: {rs}? I would like a second opinion, a third opinion, and a new referee."
        fc_line = f"{fc['name']} said: {rl}! I told VAR to check the scoreboard because I could not believe it."
        dc_line = f"{dc['name']} said: The score is {rs}. Even the VAR screen needs a moment."
    else:
        star_line = f"{fs['name']} said: {rs}? I want the VAR officials to look at the screen for a very long time."
        dog_line = f"{ds['name']} shouted: {rs}! Check it, VAR! Check it ten times! It is real!"
        fc_line = f"{fc['name']} said: {rl}! I asked VAR to check the goal and they said the same thing again."
        dc_line = f"{dc['name']} said: {rs}. I will frame the VAR screenshot."
    return [
        _soccer_scene(f"wide shot of a dark VAR room with many glowing monitors showing a busy football stadium, real human video officials in headsets sitting at the desk, colourful replay screens, photorealistic live-action photo",
                     f"VAR check in progress! {rl}. {c['research_hook']}", "the camera pans across the rows of glowing monitors while the officials lean in and point", None),
        _soccer_scene(f"close-up of a real human VAR official in a headset pointing at a big glowing replay screen showing {c['team_a']} versus {c['team_b']}, red and blue reference lines on the screen, photorealistic live-action photo",
                     "The VAR official zoomed in and said: Wait. Zoom in again. And again. Is that a goal or a pizza?", "the official drags the slow motion replay with one finger while the other official leans closer", var1),
        _soccer_scene(f"{lk(fs)} leaning over the VAR desk in the dark room, pointing at the replay screen with a worried face, the officials in headsets around him, photorealistic live-action photo",
                     star_line, f"{fs['name']} taps the screen and points at the lines while the officials hold up their hands", fs["voice"]),
        _soccer_scene(f"{lk(ds)} standing behind the VAR desk with his arms crossed, staring at the glowing replay screen, the officials and {lk(fs)} beside him, photorealistic live-action photo",
                     dog_line, f"{ds['name']} shakes his head slowly and then gives the officials a thumbs up", ds["voice"]),
        _soccer_scene(f"{lk(fc)} standing at the touchline holding a phone to his ear, shouting toward the stadium tunnel, crowd behind him, photorealistic live-action photo",
                     fc_line, f"{fc['name']} waves the phone above his head and points at the tunnel camera", fc["voice"]),
        _soccer_scene(f"{lk(dc)} standing at the touchline holding a tablet above his head, pointing at the screen and laughing, crowd behind him, photorealistic live-action photo",
                     dc_line, f"{dc['name']} turns the tablet toward the camera and shrugs while fans cheer behind him", dc["voice"]),
        _soccer_scene(f"close-up of a real human VAR official holding both thumbs over a glowing monitor that shows {rs}, the crowd reflected in the glass, photorealistic live-action photo",
                     f"The VAR official checked the lines once more and said: The decision stands. {rl}. {c['research_fact']}", "the official leans back from the monitor and taps the desk once while the crowd roars on the screen", var2),
        _soccer_scene(f"{lk(fs)}, {lk(ds)} and the two VAR officials in headsets standing together in the dark VAR room pointing at the camera, glowing screens behind them, photorealistic live-action photo",
                     f"Who did VAR get right today, {c['team_a']} or {c['team_b']}? Tell us in the comments and follow for more football chaos!", "the players and the officials point at the camera while the glowing monitors flicker behind them", fs["voice"]),
    ]


def _soccer_commentary_meltdown(c, variant=0):
    """Commentary booth meltdown: two commentators lose it over the result."""
    fav = c["fav"]
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    v1, v2 = _soccer_free_voices(c, 2)
    if c["draw"]:
        c1_line = f"Commentator one shouted: A draw? {rs}! Somebody check my notes, I think the nets are broken!"
        c2_line = f"Commentator two replied: I had my speech ready for a winner. I have thrown it out of the window, {rs}!"
        star_line = f"{fs['name']} looked up at the booth and said: Calm down! We also wanted a winner!"
        coach_line = f"{fc['name']} said: {rl}. The booth is louder than our stadium."
    elif c["fav_won"]:
        c1_line = f"Commentator one shouted: {rs}! I have lost my voice, my papers, and my mind! What a game!"
        c2_line = f"Commentator two replied: I spilled my coffee all over the screen when {fav} scored. Best coffee of my life!"
        star_line = f"{fs['name']} pointed at the booth and said: {rs}! We heard you from the pitch!"
        coach_line = f"{fc['name']} said: {rl}. My players could not hear my instructions over the booth."
    else:
        c1_line = f"Commentator one shouted: {rs}! Somebody hold me, I am floating off my chair!"
        c2_line = f"Commentator two replied: I just broke my pencil, my glasses, and my heart! {rs}!"
        star_line = f"{fs['name']} looked up at the booth and said: {rs}? I can hear you laughing from here."
        coach_line = f"{fc['name']} said: {rl}. I have never heard a booth scream like that."
    return [
        _soccer_scene(f"wide shot of a bright football commentary booth high in a floodlit stadium, two real human commentators in headsets behind a desk with monitors and microphones, the glowing pitch visible through the glass behind them, photorealistic live-action photo",
                     f"Live from the commentary booth! {rl}. {c['research_hook']}", "the camera sweeps across the booth while the monitors glow and the stadium lights shine behind the glass", None),
        _soccer_scene(f"a real human football commentator in a headset jumping out of his chair in the commentary booth, waving papers in the air and shouting into the microphone, photorealistic live-action photo",
                     c1_line, "the commentator throws the papers in the air and leans over the microphone while the other commentator grabs his arm", v1),
        _soccer_scene(f"a second real human football commentator in a headset sitting beside him with a spilled coffee cup and a shocked face, papers flying around the booth, photorealistic live-action photo",
                     c2_line, "the second commentator lifts his coffee cup and misses his mouth while the papers settle on the desk", v2),
        _soccer_scene(f"{lk(fs)} on the pitch looking up toward the commentary booth with a big smile, floodlights and fans behind him, photorealistic live-action photo",
                     star_line, f"{fs['name']} cups his hands around his mouth and points up at the booth while fans cheer", fs["voice"]),
        _soccer_scene(f"{lk(ds)} on the pitch pointing up at the commentary booth and laughing, floodlights and fans behind him, photorealistic live-action photo",
                     f"{ds['name']} shouted up at the booth: {rs}! You can put the coffee down now!", f"{ds['name']} waves both arms at the booth while teammates laugh behind him", ds["voice"]),
        _soccer_scene(f"{lk(fc)} standing on the touchline looking up at the commentary booth with his hands on his hips, crowd behind him, photorealistic live-action photo",
                     coach_line, f"{fc['name']} points at the booth and shakes his head while the crowd laughs", fc["voice"]),
        _soccer_scene(f"{lk(dc)} standing on the touchline holding a water bottle and looking up at the commentary booth, crowd behind him, photorealistic live-action photo",
                     f"{dc['name']} said: I told the players to stay calm. Then I heard the booth and I lost it too.", f"{dc['name']} takes a sip of water and then laughs and points at the booth", dc["voice"]),
        _soccer_scene(f"wide shot of the commentary booth with both real human commentators standing on the desk in celebration, papers everywhere, a big glowing monitor showing {c['team_a']} versus {c['team_b']}, photorealistic live-action photo",
                     f"The official result: {rl}. {c['research_fact']} The booth is still standing, but nobody knows how.", "the two commentators raise their arms on the desk while papers fly around them and the monitor glows", v1),
        _soccer_scene(f"both real human commentators and {lk(fs)} and {lk(ds)} standing together in the commentary booth pointing at the camera, microphones in front, glowing monitors behind, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football chaos!", "the commentators and both stars point at the camera while the monitors flicker behind them", fs["voice"]),
    ]


def _soccer_fan_chat(c, variant=0):
    """Fan group chat skit: fans, phones and match stars in one noisy chat."""
    fs, ds = c["fav_star"], c["dog_star"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    v_extra = _soccer_free_voices(c, 1)[0]
    if c["draw"]:
        fav_fan_line = f"{c['fav_fan']['name']} typed in the chat: A draw? Who forgot to score? {rs}!"
        dog_fan_line = f"{c['dog_fan']['name']} replied: {rs}! I will take that point and frame it!"
        star_line = f"{fs['name']} joined the chat and typed: I saw that message. Nobody is framing anything."
        dog_star_line = f"{ds['name']} typed: I am still waiting for one more goal."
    elif c["fav_won"]:
        fav_fan_line = f"{c['fav_fan']['name']} typed in the chat: {rs}! I told you all! Never doubt me again!"
        dog_fan_line = f"{c['dog_fan']['name']} replied: {rs}? Somebody delete this chat before my boss sees it."
        star_line = f"{fs['name']} joined the chat and typed: Keep talking. I am reading every message."
        dog_star_line = f"{ds['name']} typed: I am muting this chat until next week."
    else:
        fav_fan_line = f"{c['fav_fan']['name']} typed in the chat: {rs}? I am turning my phone off and moving to the countryside."
        dog_fan_line = f"{c['dog_fan']['name']} replied: {rs}! I have typed this score forty times already!"
        star_line = f"{fs['name']} joined the chat and typed: Delete that message. Please."
        dog_star_line = f"{ds['name']} typed: I am never leaving this chat again."
    return [
        _soccer_scene(f"wide shot of a bright living room with real human football fans in {c['team_a']} and {c['team_b']} scarves sitting on a couch, phones glowing in their hands, a big TV showing a football pitch, photorealistic live-action photo",
                     f"The fan group chat is on fire! {rl}. {c['research_hook']}", "the camera pushes in toward the glowing phones while the fans jump and point at the TV", None),
        _soccer_scene(f"{c['fav_fan']['look']} sitting on a couch holding a phone with both hands, typing fast with a shocked face, scarf around the neck, photorealistic live-action photo",
                     fav_fan_line, f"{c['fav_fan']['name']} types with both thumbs and then holds the phone up to the camera", c["fav_fan"]["voice"]),
        _soccer_scene(f"{c['dog_fan']['look']} sitting beside him on the same couch holding a phone and laughing, scarf around the neck, photorealistic live-action photo",
                     dog_fan_line, f"{c['dog_fan']['name']} taps the phone screen and points at it while the other fan shakes his head", c["dog_fan"]["voice"]),
        _soccer_scene(f"close-up of two real human hands in football scarves holding a glowing phone in a dark room, bright chat bubbles on the screen, a cup of tea beside them, photorealistic live-action photo",
                     f"Then the chat went wild. One fan typed: {rs}! Another replied: Say it louder for the people in the back!", "the thumbs type faster and the chat bubbles keep popping up while the phone screen glows", v_extra),
        _soccer_scene(f"{lk(fs)} sitting in a bright locker room holding a phone and typing with a serious face, teammates in the same kit laughing behind him, photorealistic live-action photo",
                     star_line, f"{fs['name']} looks up from the phone and winks at the camera while his teammates lean in", fs["voice"]),
        _soccer_scene(f"{lk(ds)} sitting in a locker room holding a phone to his face and typing fast, teammates in the same kit around him, photorealistic live-action photo",
                     dog_star_line, f"{ds['name']} taps the phone screen and then drops it on the bench while teammates laugh", ds["voice"]),
        _soccer_scene(f"real human football fans in {c['team_a']} and {c['team_b']} scarves jumping off a couch with phones in the air, TV showing a glowing football stadium, photorealistic live-action photo",
                     f"The chat has one final message for everyone: {rl}. {c['research_fact']}", "the fans jump up together and wave their phones while the TV glows behind them", c["fav_fan"]["voice"]),
        _soccer_scene(f"three real human football fans in scarves standing together holding phones up to the camera, smiling and pointing, bright living room behind them, photorealistic live-action photo",
                     f"Who won the group chat today, {c['team_a']} or {c['team_b']}? Tell us in the comments and follow for more football chaos!", "the fans hold their phones toward the camera and point while the chat notifications light them up", c["dog_fan"]["voice"]),
    ]


def _soccer_post_interview(c, variant=0):
    """Post-match interview skit: pitch-side microphone, stars and coaches."""
    fav, dog = c["fav"], c["dog"]
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    v_int = _soccer_free_voices(c, 1)[0]
    if c["draw"]:
        ask_fav = f"The interviewer held up the microphone and asked {fs['name']}: A draw with {dog}. How do you feel?"
        ans_fav = f"{fs['name']} said: I feel like somebody forgot to score. {rs}. Ask the goalposts."
        ask_dog = f"The interviewer turned to {ds['name']} and asked: {rs}. Is that a good point for you?"
        ans_dog = f"{ds['name']} said: A very good point for me. I am going to tell this story at every birthday party."
        fc_line = f"{fc['name']} walked past and said: {rs}. The interview is over."
        dc_line = f"{dc['name']} took the microphone and said: {rl}. I will take it and run."
    elif c["fav_won"]:
        ask_fav = f"The interviewer held up the microphone and asked {fs['name']}: {rs}. Did you expect that?"
        ans_fav = f"{fs['name']} said: Of course. I told the lads we would win. Then I hid behind the goalkeeper."
        ask_dog = f"The interviewer turned to {ds['name']} and asked: {rs}. What went wrong?"
        ans_dog = f"{ds['name']} said: We lost to {fav}, but our bus has air conditioning. Small wins."
        fc_line = f"{fc['name']} walked past and said: {rs}. I am only here for the photos."
        dc_line = f"{dc['name']} took the microphone and said: {rl}. We gave {fav} a very polite scare."
    else:
        ask_fav = f"The interviewer held up the microphone and asked {fs['name']}: {rs}. How are you feeling?"
        ans_fav = f"{fs['name']} said: I am going to need a very long nap. {rs}? Somebody check the scoreboard."
        ask_dog = f"The interviewer turned to {ds['name']} and asked: {rs}. How does that feel?"
        ans_dog = f"{ds['name']} said: {rs}! I have waited my whole life for this scoreline."
        fc_line = f"{fc['name']} walked past and said: {rs}. I have already called a meeting about calling a meeting."
        dc_line = f"{dc['name']} took the microphone and said: {rl}. Somebody check if the stadium is still standing."
    return [
        _soccer_scene(f"wide shot of a bright pitch-side interview area after a football match, a real human interviewer in a suit holding a microphone, camera crew and real human fans in the stands behind, glowing floodlights, photorealistic live-action photo",
                     f"Post-match interview time! {rl}. {c['research_hook']}", "the camera moves across the interview set while the cameraman adjusts the lens and the crowd cheers behind", None),
        _soccer_scene(f"a real human football interviewer in a suit holding a microphone up to {lk(fs)} on the pitch, floodlights and fans behind, photorealistic live-action photo",
                     ask_fav, f"the interviewer pushes the microphone toward {fs['name']} while the cameras flash", v_int["voice"]),
        _soccer_scene(f"{lk(fs)} leaning toward the microphone with a big smile, {lk(fc)} in the background, pitch and floodlights behind, photorealistic live-action photo",
                     ans_fav, f"{fs['name']} taps the microphone twice and then points at the fans behind him", fs["voice"]),
        _soccer_scene(f"a real human football interviewer in a suit holding a microphone up to {lk(ds)} on the pitch, floodlights and fans behind, photorealistic live-action photo",
                     ask_dog, f"the interviewer turns and holds the microphone toward {ds['name']} while {fs['name']} laughs in the background", v_int["voice"]),
        _soccer_scene(f"{lk(ds)} holding the microphone and shrugging, {lk(dc)} behind him on the pitch, fans and floodlights, photorealistic live-action photo",
                     ans_dog, f"{ds['name']} shrugs and then points at the scoreboard with the microphone still in his hand", ds["voice"]),
        _soccer_scene(f"{lk(fc)} stopping beside the interviewer on the pitch and leaning toward the microphone, {lk(fs)} beside him, floodlights behind, photorealistic live-action photo",
                     fc_line, f"{fc['name']} leans into the microphone for one second and then walks off laughing", fc["voice"]),
        _soccer_scene(f"{lk(dc)} taking the microphone from the interviewer on the pitch and smiling, fans and floodlights behind, photorealistic live-action photo",
                     dc_line, f"{dc['name']} lifts the microphone high and points at the crowd while the interviewer laughs", dc["voice"]),
        _soccer_scene(f"wide shot of the pitch-side interview set with the interviewer, {lk(fs)} and {lk(ds)} standing in front of a glowing stadium scoreboard showing {c['team_a']} versus {c['team_b']}, photorealistic live-action photo",
                     f"The interviewer pointed at the scoreboard and said: {rl}. {c['research_fact']}", "the interviewer points up at the glowing scoreboard while the two stars nod and the crowd cheers", v_int["voice"]),
        _soccer_scene(f"the interviewer, {lk(fs)} and {lk(ds)} standing together at the pitch side pointing at the camera, microphones and floodlights, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football chaos!", "the interviewer holds the microphone to the camera while both stars point and laugh", fs["voice"]),
    ]


def _soccer_bus_ride(c, variant=0):
    """Team bus ride home skit: singing winners, quiet losers and two coaches."""
    fav, dog = c["fav"], c["dog"]
    fs, fs2, fc = c["fav_star"], c["fav_star2"], c["fav_coach"]
    ds, ds2, dc = c["dog_star"], c["dog_star2"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    if c["draw"]:
        fs_line = f"{fs['name']} said: A draw? I wanted a win, not a bus ride with extra thinking time."
        ds_line = f"{ds['name']} said: We held {fav}! I am singing the whole way home."
        fc_line = f"{fc['name']} said: {rs}. Everybody sit down and think about the first half."
        dc_line = f"{dc['name']} said: A point against {fav}? Put it on the bus playlist."
        fan_line = f"{c['dog_fan']['name']} shouted: We held {fav}! Somebody open the bus door, I have a scarf to wave!"
    elif c["fav_won"]:
        fs_line = f"{fs['name']} shouted: {rs}! Who is driving? I want a victory lap!"
        ds_line = f"{ds['name']} said: We lost to {fav}, but I got the last seat by the window. Small wins."
        fc_line = f"{fc['name']} said: {rs}. Enjoy it tonight. Tomorrow we train like we lost."
        dc_line = f"{dc['name']} said: We gave {fav} a game. Now somebody pass me the pizza box."
        fan_line = f"{c['fav_fan']['name']} shouted: {rs}! I am following the bus all the way home!"
    else:
        fs_line = f"{fs['name']} said: {rs}? I am putting my headphones on and pretending the bus is empty."
        ds_line = f"{ds['name']} shouted: {rs}! We are singing until the bus reaches the stadium tomorrow!"
        fc_line = f"{fc['name']} said: We lost to {dog}. I need a meeting about this meeting."
        dc_line = f"{dc['name']} said: {rs}! Put the pizza box in the middle of the aisle, this is a party!"
        fan_line = f"{c['dog_fan']['name']} shouted: {rs}! I have followed this team for years and today I can fly!"
    return [
        _soccer_scene(f"wide shot of a real human football team coach bus parked outside a glowing stadium at night, real human players in {c['team_a']} and {c['team_b']} kits walking to the bus, fans in scarves waving behind, photorealistic live-action photo",
                     f"On the team bus! {rl}. {c['research_hook']}", "the camera follows the players walking toward the glowing team bus while fans wave scarves", None),
        _soccer_scene(f"{lk(fs)} sitting by a big window on a team bus holding his phone, smiling or shocked, {lk(fs2)} beside him, night city lights outside, photorealistic live-action photo",
                     fs_line, f"{fs['name']} leans toward the bus window and points at the city lights while {fs2['name']} laughs", fs['voice']),
        _soccer_scene(f"{lk(ds)} sitting across the aisle on a team bus with headphones around his neck, arms crossed or laughing, {lk(ds2)} behind him, photorealistic live-action photo",
                     ds_line, f"{ds['name']} puts his headphones on, then takes them off and points at the camera", ds['voice']),
        _soccer_scene(f"{lk(fc)} standing in the aisle of a team bus holding a clipboard and a bottle of water, {lk(fs)} behind him, photorealistic live-action photo",
                     fc_line, f"{fc['name']} taps the clipboard on the seat and makes everyone sit down with a funny serious face", fc['voice']),
        _soccer_scene(f"{lk(dc)} sitting near the front of the team bus holding a pizza box, {lk(ds)} and {lk(ds2)} behind him, photorealistic live-action photo",
                     dc_line, f"{dc['name']} opens the pizza box while the players behind him cheer and reach forward", dc['voice']),
        _soccer_scene(f"a real human football fan in a {c['team_a']} or {c['team_b']} scarf standing outside the stadium waving at a moving team bus at night, other real human fans behind, photorealistic live-action photo",
                     fan_line, "the fan waves the scarf over his head and runs beside the bus while fans behind him cheer", c['dog_fan']['voice']),
        _soccer_scene(f"wide shot inside a moving team bus at night, real human football players {lk(fs)}, {lk(fs2)}, {lk(ds)} and {lk(ds2)} in club kits singing and dancing in the aisle with phone lights waving, photorealistic live-action photo",
                     f"The whole bus is singing! {rl}. {c['research_fact']}", "the players sway together in the aisle while phone lights wave and the bus moves through city lights", fs['voice']),
        _soccer_scene(f"{lk(fs)} and {lk(ds)} standing outside the team bus pointing at the camera, real human fans and stadium lights behind, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football chaos!", "both stars point at the camera and grin while the bus lights flash behind them", fs['voice']),
    ]


def _soccer_training_next_day(c, variant=0):
    """Next-day training ground skit: light session for winners, laps for the rest."""
    fav, dog = c["fav"], c["dog"]
    fs, fs2, fc = c["fav_star"], c["fav_star2"], c["fav_coach"]
    ds, ds2, dc = c["dog_star"], c["dog_star2"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    if c["draw"]:
        fs_line = f"{fs['name']} said: A draw? Fine, I will practice scoring and you practice watching."
        ds_line = f"{ds['name']} said: We held {fav}! I am doing extra laps because I feel amazing."
        fc_line = f"{fc['name']} said: {rs}. Today we practice finishing. All day."
        dc_line = f"{dc['name']} said: A point away from home? Give everyone a bib and a smile."
    elif c["fav_won"]:
        fs_line = f"{fs['name']} said: {rs}! Easy session today. I will just do keepy-uppies."
        ds_line = f"{ds['name']} said: We lost to {fav}. I have been running laps since sunrise."
        fc_line = f"{fc['name']} said: {rs}. Enjoy the win, then do the passing drill."
        dc_line = f"{dc['name']} said: We lost, so today we run. And then we run again."
    else:
        fs_line = f"{fs['name']} said: {rs}? I came to training early to forget yesterday."
        ds_line = f"{ds['name']} shouted: {rs}! Training is a party today!"
        fc_line = f"{fc['name']} said: We lost to {dog}. Today we train until the ball apologizes."
        dc_line = f"{dc['name']} said: {rs}! No laps today. Only light jogging and big smiles."
    return [
        _soccer_scene(f"wide shot of a bright football training ground in the morning, green pitch with cones and bibs, real human players in {c['team_a']} and {c['team_b']} training kits doing drills, coaches with clipboards, photorealistic live-action photo",
                     f"Next morning at training! {rl}. {c['research_hook']}", "the camera pans across the training ground while players jog between cones and coaches point", None),
        _soccer_scene(f"{lk(fs)} in a training bib doing keepy-uppies with a football on a bright pitch, smiling, {lk(fs2)} counting behind him, photorealistic live-action photo",
                     fs_line, f"{fs['name']} flicks the ball up and catches it while {fs2['name']} claps and laughs", fs['voice']),
        _soccer_scene(f"{lk(ds)} in a training bib running laps around cones with a funny tired face, {lk(ds2)} behind him, bright training pitch, photorealistic live-action photo",
                     ds_line, f"{ds['name']} runs past the camera, slows down and points at his legs while {ds2['name']} laughs", ds['voice']),
        _soccer_scene(f"{lk(fc)} standing on a training pitch holding a clipboard and a cone, pointing at a small tactics board, players in the distance, photorealistic live-action photo",
                     fc_line, f"{fc['name']} puts the cone on his head for a second and then points at the drill", fc['voice']),
        _soccer_scene(f"{lk(dc)} standing on a training pitch holding a stopwatch and a water bottle, blowing a whistle, players behind him, photorealistic live-action photo",
                     dc_line, f"{dc['name']} blows the whistle, checks the stopwatch and shakes his head with a smile", dc['voice']),
        _soccer_scene(f"a real human football fan in a {c['team_a']} scarf leaning on a fence at a training ground holding a phone and waving, real human players training behind, photorealistic live-action photo",
                     f"{c['fav_fan']['name']} shouted: {rs}! I skipped work to see this training session!", "the fan waves the scarf through the fence while the players wave back between drills", c['fav_fan']['voice']),
        _soccer_scene(f"real human football players {lk(fs)}, {lk(fs2)}, {lk(ds)} and {lk(ds2)} in training bibs standing in a rondo circle laughing, a coach in the middle trying to steal the ball, photorealistic live-action photo",
                     f"The rondo turned into chaos! {rl}. {c['research_fact']}", "the ball moves quickly around the circle while the coach spins around and the players laugh", fs2['voice']),
        _soccer_scene(f"{lk(fs)}, {lk(ds)}, {lk(fc)} and {lk(dc)} standing together on the training pitch pointing at the camera, cones and footballs around them, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football chaos!", "the players and coaches point at the camera and laugh while a football rolls past", fs['voice']),
    ]


def _soccer_dugout(c, variant=0):
    """Technical dugout skit: bench reactions, fourth official and two coaches."""
    fav, dog = c["fav"], c["dog"]
    fs, fs2, fc = c["fav_star"], c["fav_star2"], c["fav_coach"]
    ds, ds2, dc = c["dog_star"], c["dog_star2"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    v4 = _soccer_free_voices(c, 1)[0]
    if c["draw"]:
        fc_line = f"{fc['name']} shouted: A draw? Somebody check the bench, maybe we left a goal under it!"
        dc_line = f"{dc['name']} said: A point against {fav}? I am sitting down before I faint."
        bench_line = f"{fs2['name']} said: I stood up for one minute and we still did not score."
    elif c["fav_won"]:
        fc_line = f"{fc['name']} shouted: {rs}! I told you the plan would work!"
        dc_line = f"{dc['name']} said: We lost to {fav}. Where is the pizza? I need a seat and a slice."
        bench_line = f"{fs2['name']} said: Best seat in the stadium. I jumped so high I dropped my water."
    else:
        fc_line = f"{fc['name']} shouted: {rs}? I have asked the fourth official to check the scoreboard!"
        dc_line = f"{dc['name']} shouted: {rs}! I have never hugged a bench so hard!"
        bench_line = f"{ds2['name']} said: We beat {fav}! Somebody tell the bench to calm down!"
    return [
        _soccer_scene(f"wide shot of a football technical dugout beside a packed pitch at night, real human coaches shouting and substitutes in club kits sitting on the bench with towels, real human fans behind, floodlights, photorealistic live-action photo",
                     f"Dugout chaos! {rl}. {c['research_hook']}", "the camera sweeps across the dugout while coaches jump up and substitutes lean forward", None),
        _soccer_scene(f"{lk(fc)} standing on the touchline in a dark suit shouting and pointing at the pitch, fourth official nearby, crowd behind, photorealistic live-action photo",
                     fc_line, f"{fc['name']} throws both arms up and shouts toward the pitch while the crowd reacts behind him", fc['voice']),
        _soccer_scene(f"{lk(dc)} standing in the dugout with arms crossed or holding his head, players behind him, floodlights, photorealistic live-action photo",
                     dc_line, f"{dc['name']} turns to the camera, shrugs and points at the bench", dc['voice']),
        _soccer_scene(f"{lk(fs2)} and {lk(ds2)} sitting on the bench in the dugout with towels around their necks, reacting with shocked and funny faces, teammates beside them, photorealistic live-action photo",
                     bench_line, f"{fs2['name']} jumps off the bench and high-fives {ds2['name']} while the other substitutes grab their heads", fs2['voice']),
        _soccer_scene(f"a real human fourth official in a black kit standing between the two dugouts holding up a glowing substitution board, both coaches pointing at it, crowd behind, photorealistic live-action photo",
                     f"The fourth official held up the board and said: {rs}! Please sit down, both of you!", "the fourth official lifts the board high while both coaches lean in and argue with it", v4),
        _soccer_scene(f"real human football fans in {c['team_a']} and {c['team_b']} scarves leaning over the dugout shouting and laughing, real human players and coaches below, floodlights, photorealistic live-action photo",
                     f"{c['dog_fan']['name']} shouted: {rs}! I paid for this seat and I am standing on it!", "the fans wave scarves above the dugout while the coaches look up and laugh", c['dog_fan']['voice']),
        _soccer_scene(f"wide shot of both benches and coaches in the dugout after the match, {lk(fs)} and {lk(ds)} in club kits walking past, real human fans cheering behind, glowing scoreboard showing {rs}, photorealistic live-action photo",
                     f"The final whistle blew: {rl}. {c['research_fact']}", "the camera pans from the dugout to the glowing scoreboard while players shake hands and fans cheer", None),
        _soccer_scene(f"{lk(fc)}, {lk(dc)}, {lk(fs)} and {lk(ds)} standing in front of the dugout pointing at the camera, floodlights and fans behind, photorealistic live-action photo",
                     f"Who won the dugout today, {c['team_a']} or {c['team_b']}? Tell us in the comments and follow for more football chaos!", "the coaches and stars point at the camera and laugh while the bench claps behind them", fs['voice']),
    ]


def _soccer_recap_goals(c, variant=0):
    """Match recap: the verified result, the goals and the key names."""
    fav, dog = c["fav"], c["dog"]
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    research = c.get("research") or {}
    goals_line = _soccer_natural_goals(research) or c["research_hook"]
    pom, stats = _soccer_natural_facts(research)
    if c["draw"]:
        fav_line = f"{fs['name']} pushed forward for {fav}, but the winning goal never came."
        dog_line = f"{ds['name']} kept {dog} in the game and held on for the draw."
    elif c["fav_won"]:
        fav_line = f"{fs['name']} and {fav} found the goals that decided the match."
        dog_line = f"{ds['name']} fought for {dog}, but the result went against them."
    else:
        fav_line = f"{fs['name']} and {fav} could not stop the result from slipping away."
        dog_line = f"{ds['name']} and {dog} took the big result."
    return [
        _soccer_scene(f"wide shot of a packed football stadium at night with a giant glowing scoreboard showing {c['team_a']} versus {c['team_b']}, real human fans in the stands, floodlights, photorealistic live-action photo",
                     f"Match recap! {rl}. {c['research_hook']}", "the camera pans across the stadium while the scoreboard glows and fans cheer", None),
        _soccer_scene(f"close-up of a glowing football stadium scoreboard showing {rs} between {c['team_a']} and {c['team_b']}, floodlights and real human fans below, photorealistic live-action photo",
                     f"The full-time score: {rs}{c['comp_phrase']}. {goals_line}", "the camera zooms slowly into the scoreboard while the crowd moves in the stands below", None),
        _soccer_scene(f"{lk(fs)} in a {c['team_a']} kit on a floodlit pitch during a match, running with the ball or celebrating, real human fans behind, photorealistic live-action photo",
                     fav_line, f"{fs['name']} runs past the camera and points at the crowd while fans cheer", fs['voice']),
        _soccer_scene(f"{lk(ds)} in a {c['team_b']} kit on a floodlit pitch during a match, chasing the ball or reacting, real human fans behind, photorealistic live-action photo",
                     dog_line, f"{ds['name']} turns and looks up at the scoreboard while teammates run past", ds['voice']),
        _soccer_scene(f"{lk(fc)} standing on the touchline in a dark suit pointing at the pitch, {lk(dc)} beside him with arms crossed, real human fans behind, photorealistic live-action photo",
                     f"{fc['name']} and {dc['name']} watched every moment from the touchline. {rs} was the final result.", "both coaches step forward and point at the pitch, then look at each other", fc['voice']),
        _soccer_scene(f"real human football fans in {c['team_a']} and {c['team_b']} scarves in the stands celebrating or holding their heads, floodlit stadium behind, photorealistic live-action photo",
                     f"{c['dog_fan']['name']} said: {rs}! I am going to remember this match for a long time.", "the fans jump and wave scarves while the stadium lights shine behind them", c['dog_fan']['voice']),
        _soccer_scene(f"close-up of a glowing football stats screen showing {c['team_a']} versus {c['team_b']} and {rs}, real human analyst pointing at the numbers, studio lights, photorealistic live-action photo",
                     f"The match facts: {pom} {stats}".replace("  ", " ").strip() + f" {c['research_fact']}", "the analyst points at the glowing numbers while the camera pushes in on the screen", None),
        _soccer_scene(f"{lk(fs)} and {lk(ds)} in club kits standing in front of a glowing scoreboard showing {rs} pointing at the camera, photorealistic live-action photo",
                     f"Who was the real star of {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football chaos!", "both stars point at the camera and grin while the scoreboard glows behind them", ds['voice']),
    ]


def _soccer_recap_tactics(c, variant=0):
    """Match recap: how the game was won and lost on the tactics board."""
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    research = c.get("research") or {}
    _, stats = _soccer_natural_facts(research)
    stats_line = (stats or c["research_fact"]).strip()
    if c["draw"]:
        turn_line = f"Neither side found the final goal. {rs} was the finish."
        coach_line = f"{fc['name']} and {dc['name']} both changed shape, but the score stayed level."
    elif c["fav_won"]:
        turn_line = f"{c['fav']} found the goals that broke the game open."
        coach_line = f"{fc['name']} set up {c['fav']} to win it, and {dc['name']} tried to answer."
    else:
        turn_line = f"{c['dog']} took the chances and changed the game."
        coach_line = f"{dc['name']} set up {c['dog']} to win it, and {fc['name']} tried to answer."
    return [
        _soccer_scene(f"wide shot of a bright football tactics room with a big glowing tactics board and screens showing {c['team_a']} versus {c['team_b']}, real human coaches and analysts around the board, photorealistic live-action photo",
                     f"Tactics recap! {rl}. {c['research_hook']}", "the camera glides toward the glowing tactics board while the analysts point at the pitches on screen", None),
        _soccer_scene(f"{lk(fc)} standing at a glowing tactics board with magnets and arrows, pointing at the formation, real human analysts beside him, photorealistic live-action photo",
                     f"{fc['name']} set up {c['team_a']} and made changes during the match. {rs} was the final score.", "the coach moves a magnet across the board and draws an arrow while the analysts nod", fc['voice']),
        _soccer_scene(f"{lk(dc)} standing at a glowing tactics board with magnets and arrows, pointing at a different formation, real human analysts beside him, photorealistic live-action photo",
                     f"{dc['name']} set up {c['team_b']} and tried to respond. {coach_line}", "the other coach taps the board and swaps two magnets while the analysts write notes", dc['voice']),
        _soccer_scene(f"{lk(fs)} in a {c['team_a']} kit standing beside a glowing tactics board showing arrows and player positions, pointing at the board, photorealistic live-action photo",
                     f"{fs['name']} followed the plan for {c['team_a']}. {turn_line}", f"{fs['name']} points at an arrow on the board and then at the camera", fs['voice']),
        _soccer_scene(f"{lk(ds)} in a {c['team_b']} kit standing beside a glowing tactics board showing arrows and player positions, arms crossed or pointing, photorealistic live-action photo",
                     f"{ds['name']} and {c['team_b']} had their moments too. {rs} was the score on the night.", f"{ds['name']} taps the board twice and shakes his head with a small smile", ds['voice']),
        _soccer_scene(f"close-up of a glowing football analysis screen showing possession and shot numbers for {c['team_a']} versus {c['team_b']}, real human analyst pointing at the screen, studio lights, photorealistic live-action photo",
                     f"The numbers tell the story: {stats_line}", "the analyst runs a finger along the glowing numbers and circles one stat on the screen", None),
        _soccer_scene(f"real human football fans in {c['team_a']} and {c['team_b']} scarves watching a big screen showing the tactics board and {rs}, living room or fan zone, photorealistic live-action photo",
                     f"{c['fav_fan']['name']} said: Now I understand the game. {rl}, and the tactics board explains a lot.", "the fans lean toward the screen and point at the tactics board while one holds a scarf up", c['fav_fan']['voice']),
        _soccer_scene(f"{lk(fc)}, {lk(dc)}, {lk(fs)} and {lk(ds)} standing around a glowing tactics board pointing at the camera, photorealistic live-action photo",
                     f"What was the key tactic in {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football chaos!", "the coaches and stars point at the camera while the tactics board glows behind them", fc['voice']),
    ]


def _soccer_recap_verdict(c, variant=0):
    """Match recap: three talking points, the key player and the fan verdict."""
    fs, ds, fc, dc = c["fav_star"], c["dog_star"], c["fav_coach"], c["dog_coach"]
    lk = _soccer_cast_short
    rs, rl = c["result_short"], c["result_line"]
    research = c.get("research") or {}
    pom, stats = _soccer_natural_facts(research)
    pom_name = str(research.get("player_of_match") or "").strip()
    pom_line = pom or f"{fs['name']} and {ds['name']} were at the center of the match."
    v_host = _soccer_free_voices(c, 1)[0]
    if c["draw"]:
        point_one = f"{fc['name']} wanted a win, but {c['team_b']} held on for the draw."
        point_two = f"{dc['name']} will be happy with a point against {c['fav']}."
    elif c["fav_won"]:
        point_one = f"{c['fav']} took the win, and the result says {rs}."
        point_two = f"{c['dog']} will look at the chances they missed."
    else:
        point_one = f"{c['dog']} took the big result, and the score says {rs}."
        point_two = f"{c['fav']} will look at what went wrong."
    return [
        _soccer_scene(f"wide shot of a bright football recap studio with a big glowing screen showing {c['team_a']} versus {c['team_b']}, a real human host at a desk with notes, studio lights, photorealistic live-action photo",
                     f"Match recap and verdict! {rl}. {c['research_hook']}", "the camera moves toward the host while the glowing screen changes to the final score", v_host['voice']),
        _soccer_scene(f"close-up of a glowing studio screen showing the final score {rs} between {c['team_a']} and {c['team_b']}, real human host pointing at it, photorealistic live-action photo",
                     f"Talking point one: {point_one}", "the host taps the screen and the scoreboard graphic pulses while the camera zooms closer", v_host['voice']),
        _soccer_scene(f"{lk(fc)} sitting in a bright studio holding a clipboard and pointing at a screen, {lk(dc)} beside him, photorealistic live-action photo",
                     f"Talking point two: {point_two} {fc['name']} and {dc['name']} know the details.", "the two coaches point at the screen and then at each other while the host laughs", fc['voice']),
        _soccer_scene(f"{lk(fs)} in a {c['team_a']} kit sitting in a bright studio reacting to the result, smiling or shaking his head, photorealistic live-action photo",
                     f"{fs['name']} said: {rs}. That is the line that matters.", "the star leans toward the camera and points at the glowing scoreboard behind him", fs['voice']),
        _soccer_scene(f"{lk(ds)} in a {c['team_b']} kit sitting in a bright studio laughing or holding his head, photorealistic live-action photo",
                     f"{ds['name']} said: {rs}. I have already watched the highlights three times.", "the other star claps once and points at the camera while the host smiles", ds['voice']),
        _soccer_scene(f"close-up of a real human football pundit in a suit holding a tablet with {c['team_a']} and {c['team_b']} graphics on a bright studio screen, photorealistic live-action photo",
                     f"Player spotlight: {pom_line} {stats}".replace("  ", " ").strip(), "the pundit turns the tablet toward the camera while the player graphic glows behind", v_host['voice']),
        _soccer_scene(f"real human football fans in {c['team_a']} and {c['team_b']} scarves in a bright fan zone looking at a big screen showing {rs}, photos and phones in hands, photorealistic live-action photo",
                     f"Fan verdict: {c['dog_fan']['name']} said: {rs}! {c['research_fact']}", "the fans cheer and lift their scarves toward the big screen while phones light up", c['dog_fan']['voice']),
        _soccer_scene(f"{lk(fs)}, {lk(ds)} and the real human host standing in the studio pointing at the camera, glowing screen behind them, photorealistic live-action photo",
                     f"What was your verdict on {c['team_a']} versus {c['team_b']}? Tell us in the comments and follow for more football chaos!", "the stars and the host point at the camera and laugh while the studio screen glows", fs['voice']),
    ]


def _soccer_short_hook(c):
    """Short first line with the verified result and one short verified fact."""
    result = str(c.get("result_line") or "").strip().rstrip(" .")
    line = (result + ".") if result else "What a match!"
    fact = str(c.get("research_fact") or "").strip()
    for sentence in re.split(r"(?<=[.!?])\s+", fact):
        sentence = sentence.strip()
        if not sentence:
            continue
        low = sentence.lower()
        if low.startswith(("here's how", "there were", "the final score is confirmed")):
            continue
        if result and result.lower() in low:
            continue
        if len(sentence.split()) <= 15:
            line += " " + _sentence_end(sentence)
        break
    if len(line.split()) < 11:
        line += " What a match!"
    return line


# Short opening hook words for the 11 soccer skit formats, in builder order.
SOCCER_SKIT_HOOKS = (
    "LOCKER ROOM CHAOS!",
    "PRESS ROOM CHAOS!",
    "TUNNEL CHAOS!",
    "PITCH PARTY!",
    "VAR ROOM CHAOS!",
    "COMMENTARY MELTDOWN!",
    "FAN CHAT CHAOS!",
    "INTERVIEW CHAOS!",
    "TEAM BUS CHAOS!",
    "TRAINING GROUND CHAOS!",
    "DUGOUT CHAOS!",
)

# Short opening hook words for the 3 match recap formats, in builder order.
SOCCER_RECAP_HOOKS = (
    "MATCH RECAP!",
    "TACTICS RECAP!",
    "FAN VERDICT!",
)
# All soccer format hooks: 11 skits, then 3 match recaps.
SOCCER_FORMAT_HOOKS = SOCCER_SKIT_HOOKS + SOCCER_RECAP_HOOKS


def build_soccer_story(style, idea, variant=0):
    """Build a funny skit or match recap from a FotMob-verified match result, with a voice for each player."""
    match = parse_soccer_match(idea)
    if not match:
        return None
    research = style.get("research") if isinstance(style, dict) else None
    if isinstance(research, dict):
        home = research.get("home_club")
        away = research.get("away_club")
        hs = research.get("home_score")
        as_ = research.get("away_score")
        if home and away and isinstance(hs, int) and isinstance(as_, int):
            # Use the exact score and teams checked on FotMob.
            match["team_a"] = home
            match["team_b"] = away
            if hs > as_:
                winner, loser, score = home, away, f"{hs}-{as_}"
            elif as_ > hs:
                winner, loser, score = away, home, f"{as_}-{hs}"
            else:
                winner, loser, score = "", "", f"{hs}-{as_}"
            match["winner"] = winner
            match["loser"] = loser
            match["score"] = score
            match["competition"] = research.get("competition") or match.get("competition") or ""
            info_a = SOCCER_CLUB_INFO.get(home, {})
            info_b = SOCCER_CLUB_INFO.get(away, {})
            big_a, big_b = bool(info_a.get("big")), bool(info_b.get("big"))
            if big_a and not big_b:
                match["match_type"], match["big_team"], match["small_team"] = "big_small", home, away
            elif big_b and not big_a:
                match["match_type"], match["big_team"], match["small_team"] = "big_small", away, home
            elif big_a and big_b:
                match["match_type"], match["big_team"], match["small_team"] = "big_big", home, away
            else:
                match["match_type"], match["big_team"], match["small_team"] = "small_small", home, away
        match["research"] = research
    c = _soccer_ctx(match)
    v = abs(int(variant or 0))
    # Soccer videos rotate 11 skit formats and 3 match recap formats.
    builders = (
        _soccer_chaos_locker,
        _soccer_chaos_press,
        _soccer_chaos_tunnel,
        _soccer_chaos_pitch,
        _soccer_var_room,
        _soccer_commentary_meltdown,
        _soccer_fan_chat,
        _soccer_post_interview,
        _soccer_bus_ride,
        _soccer_training_next_day,
        _soccer_dugout,
        _soccer_recap_goals,
        _soccer_recap_tactics,
        _soccer_recap_verdict,
    )
    full = builders[v % len(builders)](c, v)
    fs, ds, fc = c['fav_star'], c['dog_star'], c['fav_coach']
    rs, rl = c['result_short'], c['result_line']

    # Different opening formats, not the same hook line every time.
    opening_lines = (
        _soccer_short_hook(c),
        f"Stop everything! {rs}! The whole stadium lost its mind.",
        f"{rs}! {fs['name']} could not believe it.",
        f"{rs}! Who saw that coming? Not {ds['name']}!",
        f"{rs}! {fc['name']} called the whole squad together. Nobody was ready.",
    )
    opening_positions = (0, 3, 1, 2, 4)
    opening_mode = (v + v // 4) % len(opening_lines)
    open_pos = min(opening_positions[opening_mode], len(full) - 1)
    open_scene = dict(full[open_pos])
    open_scene['line'] = opening_lines[opening_mode]
    compact = [open_scene]
    used = {open_pos}
    # Keep the verified result and checked fact when the opening is a cold open.
    if opening_mode != 0 and 0 not in used:
        hook = dict(full[0])
        hook['line'] = _soccer_short_hook(c)
        compact.append(hook)
        used.add(0)

    # Different middle lengths and scene picks so every skit has a new format.
    patterns = (
        (1, 2, 3, 4, 5),
        (2, 3, 4, 5, 6),
        (1, 3, 4, 6, 7),
        (2, 4, 5, 6, 7),
        (1, 2, 4, 5, 7),
    )
    pattern = patterns[(v // 2) % len(patterns)]
    # 5-6 scenes keep soccer videos inside the 25-35 s window after the voice
    # speed adjust. The old 6-7 scene scripts ran 36-63 s.
    want_pre = 4 + (v % 2)
    for pos in pattern:
        if len(compact) >= want_pre:
            break
        if 0 <= pos < len(full) and pos not in used:
            compact.append(dict(full[pos]))
            used.add(pos)
    for pos in range(len(full)):
        if len(compact) >= want_pre:
            break
        if pos not in used:
            compact.append(dict(full[pos]))
            used.add(pos)

    # Different ending formats: some loop, some ask a question, some tease the next match.
    if c['draw']:
        winner_question = f"Was {c['team_a']} versus {c['team_b']} a fair draw? Tell us in the comments and follow @Master_YT for more football chaos!"
        loser_react = f"{ds['name']} said: Nobody talk to me until the next win. Who are you backing? Comment below and follow @Master_YT!"
    else:
        winner_question = f"Did {c['winner']} deserve it, or was {c['loser']} robbed? Tell us in the comments and follow @Master_YT for more football chaos!"
        loser_react = f"{c['loser']} fans, are you backing your team next time? Tell us in the comments and follow @Master_YT!"
    ending_lines = (
        f"Back to the start: {rs}. Who was right? Tell us in the comments and follow @Master_YT!",
        winner_question,
        "Next matchday, the chaos continues. Who will be the star? Tell us in the comments and follow @Master_YT!",
        loser_react,
        f"One thing is sure: {rl}. What did you think of the game? Tell us in the comments and follow @Master_YT!",
    )
    ending_positions = (0, 6, 7, 4, 5)
    ending_mode = (v * 2 + v // 4) % len(ending_lines)
    end_pos = min(ending_positions[ending_mode], len(full) - 1)
    if ending_mode == 0:
        ending = _loop_scene(compact[0], ending_lines[ending_mode])
    else:
        ending = dict(full[end_pos])
        ending['line'] = ending_lines[ending_mode]
    # Every soccer video says the channel handle in the last scene.
    ending['line'] = re.sub(
        r"follow for more[^.!]*!", "follow @Master_YT for more football!", ending['line'], flags=re.I
    )
    if "@master_yt" not in ending['line'].lower():
        ending['line'] = ending['line'].rstrip() + " Follow @Master_YT!"
    compact.append(ending)
    # Drop repeated middle lines (for example the same Player of the Match
    # sentence twice). The opening hook and the end card always stay.
    seen_lines = {compact[0]['line'].strip().lower()}
    unique = [compact[0]]
    for scene in compact[1:-1]:
        key = scene['line'].strip().lower()
        if key in seen_lines:
            continue
        seen_lines.add(key)
        unique.append(scene)
    if len(compact) > 1:
        unique.append(compact[-1])
    return unique


SOCCER_CHAOS_1 = [
    {"image": "Kylian Mbappe, a real human football star with short dark hair wearing a white Real Madrid jersey number 9, and Vinicius Junior, a real human football star with short dark curly hair wearing a white Real Madrid jersey number 7, hugging and laughing in a bright Real Madrid locker room with white jerseys hanging behind them, photorealistic live-action photo",
     "line": "{Idea}. Champions League matchday was absolute chaos! Look who is finally back together.",
     "move": "Mbappe lifts Vinicius off his feet in a big hug while both laugh and the white jerseys sway behind them"},
    {"image": "Jude Bellingham, a real human football star with short dark hair wearing a white Real Madrid jersey number 5, sitting in the locker room holding a golden football trophy close to his chest, eyes closed and smiling like he is dreaming, Mbappe and Vinicius laughing behind him, photorealistic live-action photo",
     "line": "Jude Bellingham was not listening. He was too busy dreaming about the Puskas Award.",
     "move": "Bellingham hugs the golden trophy and lifts it above his head with a huge smile while Mbappe and Vinicius shake their heads laughing"},
    {"image": "a real human man in a dark military-style ceremonial uniform with gold medals holding a golden Ballon d'Or trophy in the Real Madrid locker room, Jude Bellingham in a white jersey looking up at it with wide eyes, Mbappe and Vinicius watching, photorealistic live-action photo",
     "line": "Then the door opened. A man in uniform walked in carrying the Ballon d'Or like a treasure.",
     "move": "the man in uniform lifts the golden trophy higher while Bellingham's mouth drops open and Mbappe points at it laughing"},
    {"image": "Real Madrid players Kylian Mbappe, Vinicius Junior and Jude Bellingham standing together in a white locker room in white jerseys, laughing and hugging, one holding a golden trophy, camera flashes, photorealistic live-action photo",
     "line": "Vinicius shouted: The reunion is back! Bellingham shouted: And the trophy is mine!",
     "move": "Mbappe throws his arm around Vinicius and points at Bellingham while all three jump and laugh"},
    {"image": "a young real human football star in a red and white striped jersey sitting alone on a bench in a locker room, arms crossed, jealous face, looking sideways at a golden trophy on a table, photorealistic live-action photo",
     "line": "Across the room, one young star crossed his arms. He wanted that spotlight too.",
     "move": "the young player rolls his eyes, turns his head away and sulks on the bench"},
    {"image": "a real human football coach in a dark suit standing at the Real Madrid locker room door, pointing at the celebrating players with a serious face, players in white jerseys behind him, photorealistic live-action photo",
     "line": "The coach walked in and said one thing: Celebrate tonight. Tomorrow, we work.",
     "move": "the coach claps his hands twice and points at the door while the players jump and run out laughing"},
    {"image": "close-up of Kylian Mbappe, Vinicius Junior and Jude Bellingham in white Real Madrid jerseys leaning toward the camera in the locker room, smiling and pointing at the camera, golden trophy in the middle, photorealistic live-action photo",
     "line": "Real Madrid are the only team with a perfect record! Who can stop them? Tell us in the comments!",
     "move": "the three stars point at the camera and laugh while the golden trophy shines in the middle"},
]

SOCCER_CHAOS_2 = [
    {"image": "Erling Haaland, a real human football star with long blond hair tied back wearing a sky blue Manchester City jersey number 9, sitting alone on a bench in a locker room holding an open pizza box, sad face, one empty seat beside him, photorealistic live-action photo",
     "line": "{Idea}. Champions League chaos! Erling Haaland sat alone with a pizza and an empty seat.",
     "move": "Haaland opens the pizza box, looks at the empty seat beside him and sighs loudly"},
    {"image": "Kevin De Bruyne, a real human football star with short reddish-blond hair wearing a dark blue and black Napoli jersey, standing in a stadium tunnel waving goodbye with a small suitcase, smiling, photorealistic live-action photo",
     "line": "The empty seat belonged to Kevin De Bruyne. He was already in Italy waving goodbye.",
     "move": "De Bruyne waves, turns and walks away down the tunnel while turning back for one last smile"},
    {"image": "Erling Haaland in a sky blue jersey sitting in a locker room holding a slice of pizza near his mouth, eyes watery, real human teammates Phil Foden and Jeremy Doku in sky blue jerseys sitting beside him trying not to laugh, photorealistic live-action photo",
     "line": "Haaland said: Who is going to pass to me now? Foden and Doku looked at the floor.",
     "move": "Haaland bites the pizza dramatically and wipes a tear while Foden pats his shoulder and Doku hides a laugh"},
    {"image": "Phil Foden in a sky blue jersey pointing at a tactics whiteboard in a locker room, Erling Haaland and Jeremy Doku in sky blue jerseys looking confused, pizza box on the table, photorealistic live-action photo",
     "line": "Foden drew a new plan on the board. It was just one arrow to Haaland and a drawing of a pizza.",
     "move": "Foden points at the pizza drawing, Haaland nods seriously and Doku laughs out loud"},
    {"image": "Pep Guardiola, a real human football coach in a dark suit and sky blue tie, standing in a locker room holding his head with both hands, Haaland, Foden and Doku in sky blue kits smiling behind him, photorealistic live-action photo",
     "line": "The coach walked in, looked at the drawing and held his head. That is not a tactic, he said.",
     "move": "the coach slaps his forehead while Haaland lifts the pizza box and offers him a slice"},
    {"image": "Erling Haaland in a sky blue jersey standing at the door of a locker room holding a pizza box, Phil Foden and Jeremy Doku in sky blue behind him making funny faces, photorealistic live-action photo",
     "line": "Haaland took a selfie with the pizza and said: We will be fine. Trust me.",
     "move": "Haaland grins, holds the pizza box high and takes the selfie while Foden and Doku pose behind him"},
    {"image": "Erling Haaland in a sky blue jersey leaning toward the camera with a serious face, Phil Foden and Jeremy Doku in sky blue pointing at him behind, locker room background, photorealistic live-action photo",
     "line": "Manchester City dropped points, and Haaland still missed De Bruyne! Who should replace him? Tell us in the comments!",
     "move": "Haaland points at the camera, then bites the last slice of pizza while Foden and Doku laugh"},
]

SOCCER_CHAOS_3 = [
    {"image": "Ousmane Dembele, a real human football star with short dark hair wearing a navy blue PSG jersey number 10, and Achraf Hakimi, a real human football star with short dark hair wearing a navy blue PSG jersey number 2, sitting at a restaurant table arguing and pointing at each other, team bus and stadium lights outside the window, photorealistic live-action photo",
     "line": "{Idea}. Champions League chaos! PSG dropped points and the table went crazy.",
     "move": "Dembele throws both hands up in the air while Hakimi leans across the table pointing back at him"},
    {"image": "a real human football star in a white and yellow Roma jersey standing over a restaurant table holding a football and demanding with open hands, Dembele and Hakimi in navy blue PSG kits looking annoyed, photorealistic live-action photo",
     "line": "Then a rival player walked over and demanded an apology. You took our points, he shouted.",
     "move": "the player sets the ball on the table and points at Dembele while Hakimi stands up from his chair"},
    {"image": "Luis Enrique, a real human football coach in a dark suit, standing at the restaurant door holding his forehead with both hands, Dembele and Hakimi in navy blue PSG kits behind him, photorealistic live-action photo",
     "line": "The PSG coach walked in, turned around and walked straight back out. He had seen enough.",
     "move": "the coach spins around and leaves through the door while Dembele and Hakimi wave their arms and argue on"},
    {"image": "real human Barcelona players in turquoise away jerseys sitting on a bench in a locker room holding their stomachs and looking sick, one lying on the bench with a towel on his forehead, worried faces, photorealistic live-action photo",
     "line": "Meanwhile, Barcelona arrived at their locker room and suddenly everyone felt sick.",
     "move": "the Barcelona players hold their stomachs and lean forward while one slumps back on the bench with his mouth open"},
    {"image": "Raphinha, a real human football star in a turquoise Barcelona jersey number 11, and Pedri, a real human football star in a turquoise Barcelona jersey number 8, sitting on a locker room bench holding their stomachs and groaning, other teammates suffering around them, photorealistic live-action photo",
     "line": "Raphinha said: I cannot play. Pedri said: I cannot stand. The coach did not know what to do.",
     "move": "Raphinha lies down on the bench while Pedri covers his mouth and waves for help"},
    {"image": "Hansi Flick, a real human football coach in a black jacket holding a clipboard, standing at a Barcelona locker room door with a shocked face, players in turquoise jerseys holding their stomachs behind him, photorealistic live-action photo",
     "line": "The coach looked at his clipboard, looked at his players, and said: We have eleven players, right?",
     "move": "the coach lowers his clipboard and looks around as two players run past him holding their mouths"},
    {"image": "real human Barcelona players in turquoise jerseys lying across a locker room floor and benches in funny sick poses, one hand on stomach and thumbs up at the camera, the coach shaking his head, photorealistic live-action photo",
     "line": "Barcelona still scored four! PSG dropped points! Which moment was the craziest? Tell us in the comments!",
     "move": "the players give weak thumbs up to the camera while the coach covers his face with one hand"},
]

SOCCER_CHAOS_4 = [
    {"image": "wide shot of a bright Champions League stadium tunnel before a big match, real human players in white Real Madrid and blue-red Barcelona kits walking side by side with headphones and serious faces, photorealistic live-action photo",
     "line": "{Idea}. Matchday was absolute chaos! Nobody was ready for what happened next.",
     "move": "the players slow down and glance at each other as the bright tunnel lights shine overhead"},
    {"image": "Kylian Mbappe in a white Real Madrid jersey number 9 and Lamine Yamal in a blue and red Barcelona jersey number 10 facing each other in a stadium tunnel, both smiling with arms crossed, photorealistic live-action photo",
     "line": "Mbappe smiled at Yamal and said: Tonight, the king goes home happy.",
     "move": "Mbappe points at the pitch and laughs while Yamal shakes his head with a confident smile"},
    {"image": "Jude Bellingham in a white Real Madrid jersey number 5 standing in a stadium tunnel holding an imaginary golden trophy over his head, smiling, players in white around him, photorealistic live-action photo",
     "line": "Bellingham heard it and lifted a golden imaginary trophy over his head.",
     "move": "Bellingham lifts the imaginary trophy high and holds it with both hands while laughing"},
    {"image": "two real human football stars in white Real Madrid and blue-red Barcelona kits slipping on a wet floor in a stadium tunnel, arms flying, funny shocked faces, teammates behind them covering their mouths, photorealistic live-action photo",
     "line": "Then the lights flickered, and the tunnel floor became an ice rink!",
     "move": "both players slide and spin with arms waving while teammates jump back and burst out laughing"},
    {"image": "a real human referee in a black kit standing in a stadium tunnel with both hands on his head, Mbappe and Yamal pointing at each other, players laughing around them, photorealistic live-action photo",
     "line": "The referee blew his whistle and said: No one moves until I find out who watered the floor.",
     "move": "the referee points at everyone, then at the wet floor while Mbappe and Yamal laugh and shrug"},
    {"image": "real human players in white Real Madrid and blue-red Barcelona kits helping each other up from a wet stadium tunnel floor, laughing, wet jerseys, referee shaking his head, photorealistic live-action photo",
     "line": "Both teams helped each other up. Then they walked out laughing like nothing happened.",
     "move": "Mbappe and Yamal pull each other up and pat each other on the back while the referee walks away"},
    {"image": "Kylian Mbappe, Lamine Yamal and Jude Bellingham in white and blue-red kits standing together in a stadium tunnel pointing at the camera and laughing, bright stadium behind, photorealistic live-action photo",
     "line": "Who are the kings of Europe? Mbappe or Yamal? Tell us in your comments!",
     "move": "the three stars point at the camera and laugh while the stadium lights shine behind them"},
]

SOCCER_CHAOS_5 = [
    {"image": "Erling Haaland in a sky blue Manchester City jersey number 9, Mohamed Salah in a red Liverpool jersey number 11 and Bukayo Saka in a red and white Arsenal jersey number 7 sitting at a press conference table with microphones, staring at each other with funny serious faces, photorealistic live-action photo",
     "line": "{Idea}. Champions League chaos! Three Premier League stars sat in the press room and nobody smiled.",
     "move": "Haaland leans forward and taps his microphone, Salah folds his arms and Saka sips water slowly"},
    {"image": "Erling Haaland in a sky blue jersey pointing at a big screen with a goal replay, Mohamed Salah in red pointing at the same screen, Bukayo Saka in red and white covering his mouth and laughing, press room, photorealistic live-action photo",
     "line": "Haaland said: I scored the best goal. Salah said: Mine was better.",
     "move": "Haaland and Salah stand up and point at each other while Saka spits out his water laughing"},
    {"image": "Bukayo Saka in a red and white Arsenal jersey holding a remote control and pointing at a TV screen with a funny replay, Haaland and Salah staring at the screen, press room, photorealistic live-action photo",
     "line": "Saka pressed play and showed a replay of Haaland missing an empty goal. The room went silent.",
     "move": "Saka replays the miss on the screen while Haaland drops his head on the table and Salah laughs out loud"},
    {"image": "Pep Guardiola, a real human football coach in a dark suit and sky blue tie, sitting at a press table holding a microphone and laughing nervously, Haaland beside him in a sky blue jersey with a towel over his head, photorealistic live-action photo",
     "line": "The coach took the microphone and said: Next question, please!",
     "move": "the coach waves his hand quickly while Haaland peeks out from under the towel and Salah points and laughs"},
    {"image": "a real human football coach in a red tie holding a golden manager of the month trophy at a press table, Bukayo Saka in a red and white Arsenal jersey clapping behind him, cameras flashing, photorealistic live-action photo",
     "line": "Then another coach walked in with a golden trophy and the whole room stood up.",
     "move": "the coach lifts the golden trophy and smiles while Saka claps and the cameras flash"},
    {"image": "Erling Haaland, Mohamed Salah and Bukayo Saka in their club kits standing together in a press room taking a funny selfie, making faces, microphones on the table, photorealistic live-action photo",
     "line": "In the end, all three agreed on one thing: the referee was the real star of the night.",
     "move": "the three players lean in for a selfie and make funny faces while cameras keep flashing"},
    {"image": "Erling Haaland, Mohamed Salah and Bukayo Saka in their club kits standing in front of a big glowing football tactics screen, pointing at the camera and smiling, press room, photorealistic live-action photo",
     "line": "Which Premier League star will win the Champions League? Tell us in the comments!",
     "move": "each player points at the camera in turn and laughs while the big screen glows behind them"},
]

# --------------------------------------------------------------------------
# Roblox "In this town" absurd comedy stories (reference style)
# --------------------------------------------------------------------------

def _rbx(image, line, move):
    return {"image": image, "line": line, "move": move}


ROBLOX_GAG_BALD = [
    _rbx("bright Roblox town street with simple brick buildings, green trees and blue sky, a row of classic blocky bald Roblox avatars with yellow heads and simple smiley faces, and in the center a classic blocky Roblox narrator avatar with long blond hair, black jacket, yellow arms and a golden crown sitting on a golden throne",
         "In this town, everybody is bald, except me.",
         "the crowned narrator waves both arms from the golden throne while the bald Roblox avatars turn their heads and stare at his hair"),
    _rbx("classic blocky bald Roblox avatar Danny in a blue shirt polishing his shiny yellow head with a white cloth in front of a small Roblox house, while bald Roblox avatar Marcus in a red shirt holds a comb and looks into Danny's shiny head like a mirror",
         "Danny polishes his head every morning. Marcus uses his head as a mirror.",
         "Danny rubs his shiny head faster with the cloth while Marcus leans in, fixes his comb and gives a thumbs up to the shiny head"),
    _rbx("classic blocky bald Roblox avatar Leo in a purple suit holding his glowing head like a flashlight in a dark Roblox alley, lighting a trash can, while little bald Roblox avatar Sam in a green shirt stands beside him with arms crossed and sunglasses on",
         "Leo uses his head as a flashlight. Even little Sam was bald before it was cool.",
         "Leo turns his glowing head left and right like a flashlight while Sam lowers his sunglasses and nods coolly"),
    _rbx("classic blocky Roblox narrator avatar with long blond hair and a golden crown standing on a golden throne platform in a bright Roblox town square, bald classic Roblox avatars kneeling and bowing around him, gold coins on the ground",
         "So in this town, hair is worth more than gold. If you have hair, you get treated like royalty. And only one person has hair. Me.",
         "the narrator points at his hair and laughs loudly while the bald Roblox avatars bow lower and gold coins bounce on the ground"),
    _rbx("red carpet leading to a golden throne on a bright Roblox town street, bald classic yellow-head Roblox avatars bowing on both sides, bald Roblox avatar Danny in a blue shirt fanning the crowned narrator with a giant green leaf",
         "They bow when I walk by. They roll out the red carpet. Danny fans me all day.",
         "the narrator struts down the red carpet and sits on the throne while Danny fans him faster and the bald crowd bows"),
    _rbx("classic blocky Roblox avatar Justin in a dark shirt holding a golden crown carefully above the head of the blond-haired narrator on a golden throne, bright Roblox town street behind them",
         "Justin holds my crown over my head so it does not squash my hair.",
         "Justin lowers the crown very slowly with a worried face while the narrator holds one finger up to warn him"),
    _rbx("giant glowing golden DNA double helix floating in the blue sky above a bright Roblox town, the blond-haired classic Roblox narrator standing below looking proud, bald Roblox avatars watching from the street",
         "You are probably wondering why I still have hair. I was born with a defective gene. It makes my hair grow.",
         "the narrator points at the glowing golden DNA helix and his hair grows longer in the wind while the bald Roblox avatars gasp"),
    _rbx("green alien Roblox avatar with big black almond eyes flying a black UFO with glowing green lights above a bright Roblox town street, firing a purple and pink beam from a ray gun, bald Roblox avatars Danny, Marcus and Sam running below, a glowing DNA helix getting zapped",
         "Then Plus Power invaded Earth with an anti-hair ray. Zap! Danny's hair gone. Zap! Marcus's hair gone. Zap! Even the hair gene was gone.",
         "the UFO fires three quick purple zaps across the street while the bald avatars duck and the glowing DNA helix disappears"),
    _rbx("blond-haired crowned classic Roblox narrator standing face to face with the green alien Plus Power holding a colorful ray gun on a bright Roblox town street, the alien turning brighter green and sweating nervously, black UFO behind him",
         "Then he pointed the ray at me. But I knew his secret. I whispered: I know how old you are.",
         "the narrator leans in and whispers while the green alien freezes, turns brighter green and slowly lowers the ray gun"),
    _rbx("green alien Plus Power flying away in a black UFO dropping a woven fruit basket with bananas and apples, the blond-haired crowned narrator sitting on a golden throne catching the basket, bald Roblox avatars bowing around him on a bright Roblox town street",
         "If that got out, he would have to use the senior discount. So he flew away and sends me a fruit basket every week. Now everybody is bald, except me.",
         "the alien UFO zooms away while the narrator catches the fruit basket on his throne and waves at the camera"),
]

ROBLOX_GAG_TINY = [
    _rbx("bright Roblox town street with small brick buildings and green trees, a normal-size classic blocky Roblox narrator avatar with a yellow head, blue shirt, jeans and red cape standing tall with arms crossed, surrounded by tiny knee-high classic blocky Roblox avatars with yellow heads looking up at him",
         "In this town, everybody is tiny, except me.",
         "the narrator flexes his arms and laughs while the tiny knee-high Roblox avatars jump up and wave at him"),
    _rbx("giant blue sneaker and giant cereal bowl on a bright Roblox street, tiny classic blocky Roblox avatar Max in a green shirt sliding down the giant shoe like a slide, tiny Roblox avatar Mia in a pink shirt splashing inside the cereal bowl like a swimming pool",
         "Mini Max uses my shoe as a slide. Mini Mia uses my cereal bowl as a swimming pool.",
         "tiny Max slides down the giant shoe with both arms up while tiny Mia splashes milk in the cereal bowl"),
    _rbx("normal-size classic blocky Roblox narrator avatar with a blue shirt and red cape laughing, tiny classic blocky Roblox avatar Zoe in a purple shirt peeking out of his shirt pocket and waving, bright Roblox town street",
         "Mini Zoe hides in my shirt pocket. She says hide and seek is not fair anymore.",
         "Zoe pops out of the shirt pocket and waves both hands while the narrator laughs and shrugs"),
    _rbx("normal-size classic blocky Roblox narrator avatar in a blue shirt and red cape standing on a golden platform like a giant king, a crowd of tiny classic blocky Roblox avatars bowing below him, big golden crown on his head, bright Roblox town square",
         "So in this town, being tall is worth more than gold. If you are tall, you get treated like royalty. And only one person is tall. Me.",
         "the narrator raises both arms like a king while the tiny crowd below jumps and cheers"),
    _rbx("giant classic blocky Roblox narrator in a blue shirt and red cape walking on a tiny red towel carpet, crowd of tiny classic yellow-head Roblox avatars bowing on both sides, tiny Max in a green shirt fanning him with a giant green leaf",
         "They bow when I walk by. They roll out the red carpet. Mini Max fans me with a leaf.",
         "the narrator takes one giant step onto the red towel while tiny Max waves the leaf and the tiny crowd bows"),
    _rbx("tiny classic blocky Roblox avatar Zoe in a purple shirt sitting on the shoulder of the normal-size narrator in a blue shirt and red cape, holding a tiny golden crown above his head, bright Roblox town street",
         "Mini Zoe sits on my shoulder holding my crown so it does not fall.",
         "Zoe wobbles on his shoulder and hugs the tiny crown while the narrator holds one hand up to catch it"),
    _rbx("giant glowing golden DNA double helix floating in the sky above a bright Roblox town, normal-size classic blocky Roblox narrator in a blue shirt and red cape standing tall below, tiny classic yellow-head Roblox avatars watching around his shoes",
         "You are probably wondering why I am still tall. I was born with a giant gene. It makes me grow every day.",
         "the narrator stretches his arms high and grows a little taller while the tiny Roblox avatars gasp and look up"),
    _rbx("green alien Roblox villain with big black eyes flying a black UFO with green lights above a bright Roblox town street, firing a purple shrink ray, tiny classic yellow-head Roblox avatars Max and Mia ducking below, a glowing golden DNA helix getting zapped",
         "Then the Shrinker flew in with a shrink ray. Zap! Max got smaller. Zap! Mia got smaller. Zap! Even the tall gene got zapped.",
         "the UFO shoots purple beams across the street while tiny Max and Mia shrink even smaller and the golden DNA helix fades away"),
    _rbx("normal-size classic blocky Roblox narrator in a blue shirt and red cape facing the green alien Shrinker holding a purple shrink ray on a bright Roblox town street, the alien turning bright green and nervous, black UFO behind",
         "Then he pointed the ray at me. But I knew his secret. I whispered: I know you sleep with a night light.",
         "the narrator leans down and whispers while the alien freezes, blushes bright green and slowly lowers the shrink ray"),
    _rbx("green alien Shrinker flying away in a black UFO, normal-size classic blocky Roblox narrator standing on a golden platform holding a giant woven fruit basket, tiny classic yellow-head Roblox avatars cheering at his feet, bright Roblox town street",
         "If that got out, nobody would be scared of him again. So he flew away and sends me a giant fruit basket every week. Now everybody is tiny, except me.",
         "the UFO zooms away while the narrator catches the fruit basket and the tiny avatars jump and cheer"),
]

ROBLOX_GAG_INVISIBLE = [
    _rbx("bright Roblox town street with simple brick buildings, blue sky and green trees, a visible classic blocky Roblox narrator avatar with a yellow head, brown hair, red jacket and jeans standing confidently, surrounded by floating clothes and accessories of invisible classic Roblox avatars: a floating blue cap and glasses, an empty blue hoodie, floating jeans and sneakers",
         "In this town, everybody is invisible, except me.",
         "the narrator waves at the floating clothes while the empty blue hoodie bounces and the floating cap tips itself"),
    _rbx("shop window on a bright Roblox town street, an empty blue hoodie holding a floating sponge and washing the window by itself, while a floating pink hat and floating sunglasses bump into a street lamppost nearby",
         "Danny washes windows with no hands. Mia bumps into lampposts every morning.",
         "the sponge scrubs the window fast while invisible Mia stumbles into the lamppost and her floating glasses spin"),
    _rbx("dark Roblox alley at night, a floating red sneaker and floating backpack walking while a floating flashlight shines a beam down at the red sneaker, invisible classic Roblox avatar Max, bright town lights behind",
         "Max carries a flashlight everywhere. It is the only way he can find his shoes.",
         "the floating flashlight beam swings down to the floating red sneakers and they wiggle in the light"),
    _rbx("visible classic blocky Roblox narrator avatar in a red jacket sitting on a golden throne in a bright Roblox town square, floating hats, empty shirts and floating shoes bowing around him, gold coins on the ground",
         "So in this town, being seen is worth more than gold. If people can see you, you get treated like royalty. And only one person is visible. Me.",
         "the narrator spreads his arms and smiles while the floating clothes bow low around the golden throne"),
    _rbx("visible classic blocky Roblox narrator in a red jacket walking down a red carpet on a bright Roblox town street, floating clothes and hats bowing on both sides, a floating green leaf fanning him",
         "They bow when I walk by. They roll out the red carpet. Mia fans me with a leaf.",
         "the narrator struts down the red carpet while the floating leaf fans him and the floating hats dip"),
    _rbx("a golden crown floating above the head of the visible classic blocky Roblox narrator sitting on a golden throne, held up by a pair of floating white gloves, bright Roblox town street",
         "Danny holds my crown above my head so it does not mess my hair.",
         "the floating crown wobbles and the narrator reaches up quickly to steady it"),
    _rbx("giant glowing golden DNA double helix floating in the sky above a bright Roblox town, visible classic blocky Roblox narrator in a red jacket standing proud below, floating hats and clothes watching around him",
         "You are probably wondering why I am still visible. I was born with a visible gene. Everyone else lost theirs when the Fader came.",
         "the narrator points at the glowing golden DNA helix and all the floating clothes turn toward him"),
    _rbx("tall purple shadow Roblox villain with glowing white eyes and a purple cape floating on a dark cloud above a bright Roblox town street, firing a pink fade ray from a ray gun, floating clothes and a glowing golden DNA helix fading into sparkles below",
         "Then the Fader flew in with a fade ray. Zap! Danny faded away. Zap! Mia faded away. Zap! Even the visible gene faded.",
         "the purple figure shoots pink beams across the street while floating clothes pop into sparkles and the golden DNA helix fades"),
    _rbx("visible classic blocky Roblox narrator in a red jacket facing the tall purple shadow villain holding a pink ray gun on a bright Roblox town street, the villain looking embarrassed and turning pink, dark cloud behind him",
         "Then he pointed the ray at me. But I knew his secret. I whispered: I know your real name is Kevin.",
         "the narrator leans in and whispers while the purple villain gasps, drops his shoulders and slowly lowers the ray gun"),
    _rbx("tall purple shadow villain flying away on a small cloud, visible classic blocky Roblox narrator in a red jacket sitting on a golden throne catching a woven fruit basket, floating hats and clothes bouncing and cheering, bright Roblox town street",
         "If that got out, nobody would be scared of him again. So he flew away and sends me a fruit basket every week. Now everybody is invisible, except me.",
         "the purple villain zooms away while the narrator catches the fruit basket and the floating clothes bounce and cheer"),
]

ROBLOX_GAG_GREEN = [
    _rbx("bright Roblox town park with green trees and blue sky, a crowd of bright green classic blocky Roblox avatars with simple smiley faces and colorful shirts, and in the middle a normal classic Roblox narrator avatar with a yellow head, red shirt, blue pants and a golden crown standing on a rock",
         "In this town, everybody is green, except me.",
         "the narrator points at himself and grins while the green Roblox avatars wave their green arms"),
    _rbx("green classic blocky Roblox avatar Danny in a blue shirt standing in green park bushes hugging a tree, almost hidden in the leaves, while green Roblox avatar Mia in a purple shirt waves at the same tree like family, bright Roblox park",
         "Danny hides in the bushes and nobody can find him. Mia thinks every tree is family.",
         "Danny pops out of the bush and hugs the tree while Mia waves happily at the tree"),
    _rbx("green classic blocky Roblox avatar Max in a red shirt standing proudly next to a green street traffic light on a bright Roblox town road, the normal yellow-head narrator in a red shirt pointing at Max and laughing",
         "Max stood next to the traffic light, and every car stopped to let him cross.",
         "Max puffs his chest proudly while the narrator laughs and holds his stomach"),
    _rbx("normal classic blocky Roblox narrator avatar with a yellow head and red shirt sitting on a golden throne in a bright Roblox town square, crowd of bright green classic Roblox avatars bowing around him, gold coins on the ground",
         "So in this town, being a normal color is worth more than gold. If you are not green, you get treated like royalty. And only one person is not green. Me.",
         "the narrator dusts off his red shirt and grins while the green crowd bows lower"),
    _rbx("normal classic blocky Roblox narrator with a yellow head and red shirt walking down a red carpet on a bright Roblox town street, green classic Roblox avatars bowing on both sides, green Roblox avatar Mia fanning him with a giant green leaf",
         "They bow when I walk by. They roll out the red carpet. Mia fans me with a giant leaf.",
         "the narrator walks down the red carpet and waves while Mia fans him faster"),
    _rbx("green classic blocky Roblox avatar Danny in a blue shirt holding a golden crown above the head of the normal yellow-head narrator sitting on a golden throne, bright Roblox town street",
         "Danny holds my crown above my head so it does not squish my hair.",
         "Danny lowers the crown slowly with his tongue out while the narrator watches nervously"),
    _rbx("giant glowing golden DNA double helix floating in the sky above a bright Roblox town, normal classic yellow-head Roblox narrator in a red shirt standing below, green classic Roblox avatars watching around him",
         "You are probably wondering why I am still not green. I was born with a normal gene. It makes me stay this color.",
         "the narrator points at his arm and the golden DNA helix glows brighter while the green Roblox avatars gasp"),
    _rbx("tall Roblox villain the Painter in a white paint-splattered suit holding a giant ray gun shooting bright green paint, flying in a small UFO above a bright Roblox town street, green paint splashes hitting green classic Roblox avatars and a glowing golden DNA helix turning green",
         "Then the Painter flew in with a green ray. Splash! Danny turned green. Splash! Mia turned green. Splash! Even the normal gene got painted green.",
         "the Painter fires three big green paint splashes across the street while everyone turns bright green and the golden helix turns green"),
    _rbx("normal classic yellow-head Roblox narrator in a red shirt facing the tall Painter in a white paint-splattered suit holding a green paint ray on a bright Roblox town street, the Painter looking nervous and hiding the ray behind his back",
         "Then he pointed the ray at me. But I knew his secret. I whispered: I know you buy your paint from the dollar store.",
         "the narrator leans in and whispers while the Painter gasps and hides the paint ray behind his back"),
    _rbx("the Painter in a white suit flying away on a paint cloud, normal classic yellow-head Roblox narrator in a red shirt sitting on a golden throne catching a woven fruit basket, green classic Roblox avatars cheering around him, bright Roblox town street",
         "If that got out, nobody would pay full price again. So he flew away and sends me a fruit basket every week. Now everybody is green, except me.",
         "the Painter zooms away while the narrator catches the fruit basket and the green crowd cheers"),
]

ROBLOX_GAG_ROBOT = [
    _rbx("bright Roblox town street with simple brick buildings and blue sky, a group of shiny grey robot classic blocky Roblox avatars with square heads, glowing blue eyes and antennas, and in the middle a normal classic yellow-head Roblox narrator avatar in a black hoodie and blue pants with a golden crown",
         "In this town, everybody is a robot, except me.",
         "the grey robots beep and raise their metal claw arms while the narrator waves awkwardly at the camera"),
    _rbx("bright Roblox kitchen, shiny grey robot classic Roblox avatar Danny with a blue screen chest plugged into a giant toaster with a cord, toast popping up in the air, while grey robot avatar Max with red claw arms opens a soda bottle with one metal claw",
         "Danny charges himself in the toaster every morning. Max uses his robot arm as a bottle opener.",
         "toast pops out of the toaster while Danny sparks and Max opens the soda bottle with his claw"),
    _rbx("small grey robot classic Roblox avatar Mia with glowing blue eyes and antennas dancing stiffly in light rain on a bright Roblox street, blue sparks around her, the normal yellow-head narrator in a black hoodie holding an umbrella and laughing",
         "Mia short-circuits when it rains. She does the same dance all day.",
         "Mia sparks and repeats the same stiff robot dance while the narrator holds the umbrella and laughs"),
    _rbx("normal classic yellow-head Roblox narrator in a black hoodie sitting on a golden throne in a bright Roblox town square, grey robot classic Roblox avatars bowing stiffly around him, gold coins on the ground",
         "So in this town, being human is worth more than gold. If you have a real brain, you get treated like royalty. And only one person is human. Me.",
         "the narrator taps his head and grins while the grey robots bow with creaky metal arms"),
    _rbx("grey robot classic Roblox avatars rolling out a red carpet on a bright Roblox town street, small grey robot Mia fanning the normal yellow-head narrator with a giant leaf, other robots bowing on both sides",
         "They bow when I walk by. They roll out the red carpet. Mia fans me with a leaf.",
         "the narrator walks down the red carpet while Mia fans him and sparks slightly"),
    _rbx("shiny grey robot classic Roblox avatar Danny holding a golden crown above the head of the normal yellow-head narrator sitting on a golden throne, Danny's metal claw shaking, bright Roblox town street",
         "Danny holds my crown above my head with his robot claw so it does not squish my hair.",
         "Danny's metal claw shakes and the crown tilts while the narrator grabs it quickly with both hands"),
    _rbx("giant glowing golden DNA double helix floating in the sky above a bright Roblox town, normal classic yellow-head Roblox narrator in a black hoodie sneezing below, grey robot classic Roblox avatars watching with glowing eyes around him",
         "You are probably wondering why I am still human. I was born with a human gene. It makes me sneeze and grow hair.",
         "the narrator sneezes loudly and his hair puffs up while the golden DNA helix glows and the robots step back"),
    _rbx("giant rusty robot Roblox villain Mega Bot with glowing red eyes and a jetpack flying above a bright Roblox town street, firing a green rust ray from a giant cannon, grey robot Roblox avatars Danny, Max and Mia freezing in funny poses below, a glowing golden DNA helix turning grey",
         "Then Mega Bot flew in with a rust ray. Zap! Danny froze. Zap! Mia beeped. Zap! Even the human gene got zapped.",
         "the giant rusty robot fires green beams across the street while the robots freeze in funny poses and the golden helix turns grey"),
    _rbx("normal classic yellow-head Roblox narrator in a black hoodie facing the giant rusty robot Mega Bot holding a cannon on a bright Roblox town street, the giant robot looking nervous with wide red eyes, sparkling bolts around his metal body",
         "Then he pointed the cannon at me. But I knew his secret. I whispered: I know your batteries are from the dollar store.",
         "the narrator leans in and whispers while Mega Bot gasps, sparks nervously and slowly lowers the cannon"),
    _rbx("giant rusty robot Mega Bot flying away with a sparking jetpack, normal classic yellow-head Roblox narrator in a black hoodie sitting on a golden throne catching a woven fruit basket, grey robot classic Roblox avatars cheering with claw arms, bright Roblox town street",
         "If that got out, nobody would think he was strong again. So he flew away and sends me a fruit basket every week. Now everybody is a robot, except me.",
         "Mega Bot flies away sparking while the narrator catches the fruit basket and the grey robots cheer"),
]

# --------------------------------------------------------------------------
# Trending stories: longer, topic-specific, varied viral video formats
# --------------------------------------------------------------------------

TRENDING_TEMPLATE_ORDER = {
    "tech": ["pc", "pc", "list", "pov"],
    "sports": ["reaction", "street", "list", "pov"],
    "ent": ["street", "reaction", "pov", "list"],
    "business": ["list", "pc", "reaction", "pov"],
    "science": ["pov", "list", "pc", "street"],
    "world": ["street", "list", "reaction", "pov"],
    "general": ["pov", "pc", "street", "reaction", "list"],
}

TRENDING_SHORT_TAKES = {
    "tech": "This story can change what you buy next.",
    "sports": "This changes the next game and the arguments online.",
    "ent": "Fans are already picking sides online.",
    "business": "This can affect prices and money in your pocket.",
    "science": "This changes what we know about the world.",
    "world": "This could affect real people in the coming days.",
    "general": "This is the story everyone is sharing right now.",
}

TRENDING_CATEGORY_TAKES = {
    "tech": "This is the kind of tech story that can change what you buy next, from your phone to your next PC. If you use a computer, a phone, or AI tools every day, this is worth watching closely.",
    "sports": "For fans, this is not just one result. It changes the next game, the table, and the arguments online. Every supporter has an opinion, and the debate is already loud.",
    "ent": "Fans online are already picking sides and sharing their favorite moments. This is the kind of story that fills every feed and starts a hundred conversations.",
    "business": "This story can affect prices, jobs, and money in your pocket. People are watching closely to see what it means for their own bills and savings.",
    "science": "Stories like this change what we know about the world around us. Researchers will keep checking the details, and people will keep watching for the next update.",
    "world": "This story could affect real people, prices, and decisions in the coming days. Leaders, experts, and ordinary people are all watching what happens next.",
    "general": "This is the story everyone is opening on their phones right now. It is trending across social media, and people cannot stop sharing their opinions about it.",
}

TRENDING_CATEGORY_VISUALS = {
    "tech": "glowing computer screens and modern tech visuals",
    "sports": "stadium lights and cheering sports fans on the screens",
    "ent": "red carpet lights and colorful movie and music visuals",
    "business": "city skyline and glowing stock charts on the screens",
    "science": "space, planets, and science visuals on the screens",
    "world": "world map and city skyline visuals on the screens",
    "general": "busy city news visuals on the screens",
}

TRENDING_CATEGORY_QUESTIONS = {
    "tech": "Would you buy it, or would you skip it?",
    "sports": "Who is right about this one?",
    "ent": "Are you excited about this, or tired of hearing about it?",
    "business": "Does this affect you and your money?",
    "science": "How big do you think this discovery is?",
    "world": "What do you think should happen next?",
    "general": "What is your take on this story?",
}

# Each template is a list of 10 scenes: (image prompt, narration line, movement).
TRENDING_TEMPLATES = {
    "pc": [
        ("Noah, a real human tech creator, 24 years old, short dark hair, wearing a black hoodie, sitting at a glowing gaming desk in a cozy room at night, dual monitors glowing with colorful blurred news graphics, a clear RGB desktop PC tower with spinning colorful fans beside him, looking at the camera and smiling, photorealistic live-action photo, sharp focus, natural skin texture, professional lighting",
         "Stop scrolling. Today's big story is this: {headline}",
         "Noah leans toward the camera and points at the glowing monitors while the RGB fans spin faster"),
        ("close-up of a clear RGB desktop PC tower with colorful spinning fans on a wooden gaming desk, Noah's real human hand pointing at the glass side panel, glowing monitors blurred behind, {visual_theme}, photorealistic live-action photo, sharp focus, high detail",
         "Here is the key part: {angle_text}. I read the whole story so you do not have to.",
         "Noah taps the glass side panel of the PC tower and the RGB lights change color"),
        ("Noah, the real human tech creator in a black hoodie, leaning on his gaming desk explaining to the camera, one hand open, dual monitors glowing behind him, RGB PC tower on the side, photorealistic live-action photo, sharp focus, natural face",
         "Here is the short version. {subject} is everywhere right now, and everyone has an opinion.",
         "Noah counts on his fingers and leans closer to the camera while the monitors glow behind him"),
        ("over-the-shoulder shot of Noah's real human hands typing fast on a mechanical keyboard with colorful lights, a monitor showing glowing blurred news graphics, a coffee mug steaming on the desk, photorealistic live-action photo, sharp focus",
         "The full headline says: {headline}. That is the part people are sharing the most.",
         "Noah's hands type faster on the keyboard and he reaches for the coffee mug"),
        ("Noah, real human tech creator in a black hoodie, leaning back in a gaming chair with both hands on his head in surprise, RGB PC tower glowing behind him, {visual_theme}, photorealistic live-action photo, sharp focus",
         "{category_take}",
         "Noah drops his hands from his head and points at the monitor with his mouth open"),
        ("top-down close-up of a real human hand scrolling a smartphone showing a glowing comment section, beside a glowing laptop and mechanical keyboard on a gaming desk, RGB lights reflecting on the wood, photorealistic live-action photo, sharp focus",
         "I checked the comments under the story. Some people love it. Some people say it is a terrible idea.",
         "the thumb scrolls down the glowing comment section and stops to tap a reply"),
        ("Noah, real human tech creator in a black hoodie, holding up a computer graphics card and talking to the camera, RGB PC tower and glowing monitors behind him, {visual_theme}, photorealistic live-action photo, sharp focus",
         "My PC, my phone, and every feed I opened are all talking about the same thing: {subject}.",
         "Noah turns the graphics card in his hand and points at the glowing monitors behind him"),
        ("Noah, real human tech creator in a black hoodie, standing beside a big glowing monitor showing colorful blurred charts, pointing at the screen with a serious face, dark room with RGB lights, photorealistic live-action photo, sharp focus",
         "And here is the part to watch. What happens next with {subject} could change the whole conversation.",
         "Noah steps closer to the monitor and traces a glowing line on the screen with his finger"),
        ("Noah, real human tech creator in a black hoodie, sitting back in his gaming chair with a calm smile, talking to the camera, glowing RGB PC setup and monitors around him at night, photorealistic live-action photo, sharp focus, natural face",
         "So here is my take. Do not believe every headline you see. Read the full story, then decide for yourself.",
         "Noah nods slowly and taps the desk with one finger while looking straight at the camera"),
        ("Noah, real human tech creator in a black hoodie, leaning toward the camera and pointing at the lens with a smile, glowing RGB PC setup and dual monitors behind him, {visual_theme}, photorealistic live-action photo, sharp focus",
         "{question} Tell us in the comments, and follow for more daily news.",
         "Noah points at the camera and grins while the RGB lights behind him pulse"),
    ],
    "street": [
        ("Maya, a real human reporter, 28 years old, dark hair in a ponytail, wearing a yellow jacket, holding a microphone, standing on a busy city street in the daytime, real people walking past, {visual_theme} in the background, photorealistic live-action photo, sharp focus, natural skin texture",
         "We asked real people on the street about the story everyone is talking about: {headline}",
         "Maya lifts the microphone and turns to the camera while people walk past behind her"),
        ("Maya holding a microphone out to a young real human man in a grey hoodie on a busy city street, the man laughing and talking, real people passing behind, photorealistic live-action photo, sharp focus",
         "The first person said: I saw it on my phone this morning, and I could not stop reading about {subject}.",
         "the young man gestures with both hands while Maya nods and holds the microphone closer"),
        ("Maya interviewing a real human woman in a blue coat with a shopping bag on a city sidewalk, the woman looking surprised with one hand on her cheek, photorealistic live-action photo, sharp focus, natural faces",
         "Then a woman told us: {angle_text}.",
         "the woman points at her phone screen while Maya turns the microphone toward her"),
        ("Maya standing in the middle of a busy city street surrounded by a small crowd of real human people talking and gesturing, some laughing, some shaking their heads, photorealistic live-action photo, sharp focus",
         "Some people think this is good news. Others think it is a bad idea, and they are not shy about saying it.",
         "the crowd splits into two groups gesturing at each other while Maya looks at the camera"),
        ("Maya holding a microphone to an older real human man with grey hair and a dark jacket, arms crossed on a city street, serious face, people behind, photorealistic live-action photo, sharp focus, natural face",
         "One man said: {subject} is everywhere. I just want to know what is really true.",
         "the older man uncrosses his arms and points at the camera while Maya nods"),
        ("Maya walking through a busy crowd of real human people on a city street, many people looking at their phones, bright shops behind, {visual_theme} in the background, photorealistic live-action photo, sharp focus",
         "{category_take}",
         "Maya walks forward through the crowd while people around her look up from their phones"),
        ("wide shot of a busy city crosswalk with real human people crossing and looking at phones, a huge glowing billboard in the background, daytime, photorealistic live-action photo, sharp focus",
         "We checked the story everyone is talking about: {headline}. That is why it is everywhere today.",
         "the crowd moves across the crosswalk while the billboard behind them changes color"),
        ("two real human friends standing on a city sidewalk arguing and pointing at a smartphone together, both laughing, Maya holding a microphone beside them, photorealistic live-action photo, sharp focus",
         "Two friends even argued right here. One said it is a huge deal. The other said people are making too much noise.",
         "the two friends lean toward each other pointing at the phone while Maya laughs"),
        ("Maya, real human reporter in a yellow jacket, facing the camera with a microphone, city street and {visual_theme} behind her, warm sunlight, photorealistic live-action photo, sharp focus",
         "{question}",
         "Maya raises her eyebrows and points the microphone toward the camera"),
        ("Maya smiling and waving at the camera on a busy city street, holding her microphone down, real people waving behind her, photorealistic live-action photo, sharp focus, natural face",
         "Tell us in the comments what you think, and follow for more daily news.",
         "Maya waves and takes a step toward the camera while the crowd behind her waves"),
    ],
    "reaction": [
        ("Jake and Sam, two real human friends in their twenties, sitting at a wooden table in a cozy podcast studio with two microphones, laptops, and a big TV screen glowing with colorful blurred news graphics behind them, talking and smiling, photorealistic live-action photo, sharp focus, natural faces",
         "Today we are reacting to the story blowing up everywhere: {headline}",
         "Jake leans toward his microphone while Sam turns his laptop toward the camera"),
        ("close-up of Jake, a real human man in his twenties with short brown hair in a green hoodie, staring at a laptop screen with a shocked face, podcast microphone beside him, photorealistic live-action photo, sharp focus, natural face",
         "Wait, look at this: {angle_text}.",
         "Jake leans back in his chair with wide eyes and points at the laptop screen"),
        ("Sam, a real human man in his twenties with dark curly hair in a grey sweatshirt, leaning back in a chair with arms crossed and a skeptical smile, podcast studio behind, photorealistic live-action photo, sharp focus",
         "I saw that too. {subject} is all over my feed today.",
         "Sam uncrosses his arms and gestures toward Jake with an open hand"),
        ("Jake and Sam leaning together over a laptop on a podcast table, both pointing at the glowing screen, microphones in front, photorealistic live-action photo, sharp focus",
         "Here is the thing: {headline}. That is the story everyone is sharing right now.",
         "both friends point at the laptop screen and nod at the same time"),
        ("Jake with both hands on his head in shock while Sam laughs beside him at the podcast table, big TV glowing behind them, {visual_theme}, photorealistic live-action photo, sharp focus",
         "{category_take}",
         "Jake drops his hands onto the table while Sam slaps his knee laughing"),
        ("Jake and Sam talking over each other at the podcast table, both gesturing strongly, microphones close to their mouths, photorealistic live-action photo, sharp focus",
         "We do not even agree on this. One of us thinks it is huge, and the other thinks people are overreacting.",
         "both lean toward each other arguing and pointing at the camera"),
        ("close-up of a smartphone on a podcast table showing a glowing comment section, Jake and Sam's faces lit by the screen, blurry studio behind, photorealistic live-action photo, sharp focus",
         "The comments are wild. People are picking sides fast, and every new update makes the debate bigger.",
         "Sam scrolls the phone while Jake leans in to read the comments"),
        ("Jake and Sam clinking coffee mugs together and laughing at the podcast table, laptops and microphones around them, warm lights, photorealistic live-action photo, sharp focus",
         "But we can agree on one thing: {subject} is not going away anytime soon.",
         "they clink the mugs and take a sip while nodding at the camera"),
        ("Jake and Sam facing the camera with funny serious faces at the podcast table, microphones in front, big TV glowing with {visual_theme}, photorealistic live-action photo, sharp focus",
         "{question}",
         "Jake points at the camera while Sam raises one eyebrow"),
        ("Jake and Sam smiling and pointing at the camera, podcast studio behind them, laptops and microphones on the table, photorealistic live-action photo, sharp focus",
         "Tell us in the comments, and follow so you never miss the next big story.",
         "both point at the camera and wave while the TV screen behind them glows"),
    ],
    "list": [
        ("Ava, a real human host, 27 years old, short black hair, wearing a green blazer, standing at a bright modern studio desk with a big glowing screen behind her showing colorful blurred news graphics, {visual_theme}, photorealistic live-action photo, sharp focus, natural face",
         "Three things you need to know about today's big story: {headline}",
         "Ava holds up three fingers and walks toward the camera while the screen behind her glows"),
        ("Ava pointing at a big glowing screen with a huge bright number one, modern studio, colorful lights, photorealistic live-action photo, sharp focus",
         "Number one. The headline says: {angle_text}.",
         "Ava taps the number one on the screen and turns back to the camera"),
        ("close-up of a real human hand scrolling a tablet showing a glowing news feed, Ava in the background pointing at the tablet, modern studio, photorealistic live-action photo, sharp focus",
         "Number two: {subject} is trending everywhere because people cannot agree on what it means.",
         "Ava swipes across the tablet and the glowing feed scrolls quickly"),
        ("Ava standing in the studio holding a card with three big colorful dots, big screen glowing behind her, {visual_theme}, photorealistic live-action photo, sharp focus",
         "Number three: {headline}. That is the exact headline everyone is sharing right now.",
         "Ava flips the card and points at the glowing screen behind her"),
        ("Ava walking beside a big glowing screen showing colorful blurred images related to the story, modern studio, blue and purple lights, photorealistic live-action photo, sharp focus",
         "{category_take}",
         "Ava gestures toward the screen while the images on it change one by one"),
        ("Ava touching a large glowing interactive screen with blurred comment bubbles and colorful icons, modern studio, photorealistic live-action photo, sharp focus",
         "On social media, the reaction is split. Some people say this is huge. Others say wait for the full facts.",
         "Ava swipes across the interactive screen and the comment bubbles light up"),
        ("Ava sitting on a modern studio couch leaning forward toward the camera, holding a notebook, warm lights and a glowing screen behind, photorealistic live-action photo, sharp focus, natural face",
         "Here is what to watch next. More details about {subject} may come soon, and that could change the whole story.",
         "Ava opens the notebook and points at a page while nodding at the camera"),
        ("Ava standing in the studio with a serious face, holding one finger up, big screen glowing behind her, photorealistic live-action photo, sharp focus",
         "So do not just read one headline. Read the full story and check who is saying it.",
         "Ava raises one finger and steps closer to the camera"),
        ("Ava smiling at the camera in the modern studio, big glowing screen behind her, {visual_theme}, photorealistic live-action photo, sharp focus, natural face",
         "{question}",
         "Ava smiles wider and points at the camera with one hand"),
        ("Ava waving at the camera in the bright studio, big glowing screen behind her, colorful lights, photorealistic live-action photo, sharp focus",
         "Tell us in the comments, and follow for more daily news in three points.",
         "Ava waves and points at the camera while the screen behind her flashes"),
    ],
    "pov": [
        ("close-up of a real human hand holding a smartphone scrolling a glowing social media feed, blurred busy city street in the morning behind, cinematic natural light, photorealistic live-action photo, sharp focus",
         "POV: you open your phone and everyone is talking about the same thing. {headline}",
         "the thumb scrolls fast and stops on a glowing post while the city blurs behind"),
        ("Ethan, a real human young man, 24 years old, messy brown hair, grey hoodie, walking down a busy city street with headphones around his neck, holding coffee and looking at his phone, golden morning light, photorealistic live-action photo, sharp focus, natural face",
         "I thought it was just one post. Then I saw it again. And again. {subject} was everywhere.",
         "Ethan stops walking and raises his phone closer to his face while people pass behind him"),
        ("close-up of Ethan's real human hand holding a smartphone with a glowing comment section and colorful reaction icons, blurred city street behind, photorealistic live-action photo, sharp focus",
         "Look at this part: {angle_text}. I read the whole story so you do not have to.",
         "the thumb scrolls down the glowing comments and taps on a post"),
        ("Ethan sitting on a city bench with a coffee cup in one hand and his phone in the other, surprised face, tree and busy street behind, soft sunlight, photorealistic live-action photo, sharp focus, natural face",
         "Here is the short version. {subject} is everywhere, and people cannot stop arguing about it.",
         "Ethan lowers the phone, looks up at the camera with wide eyes and takes a sip of coffee"),
        ("wide shot of a busy city street with real human people walking and looking at their phones, big glowing billboards behind, {visual_theme}, cinematic light, photorealistic live-action photo, sharp focus",
         "{category_take}",
         "the crowd walks past while the glowing billboards change color behind them"),
        ("Ethan sitting at a small coffee shop table with a laptop open showing glowing news graphics, other real human customers around him also looking at their phones, photorealistic live-action photo, sharp focus",
         "The funny part? Everyone around me was reading the same story, and nobody was talking about anything else.",
         "Ethan looks around the coffee shop and points at the other customers' phones while they nod"),
        ("close-up of Ethan's face lit by the glow of his smartphone, shocked and amused expression, nighttime city lights blurred behind, photorealistic live-action photo, sharp focus, natural face",
         "And the headline? {headline}. That is the line everyone is sharing.",
         "Ethan's eyes go wide and he turns the phone toward the camera"),
        ("Ethan walking on a city sidewalk at night, phone in his pocket, looking at the camera with a calm smile, city lights and glowing billboards behind, photorealistic live-action photo, sharp focus",
         "My advice? Read the full story before you share it. Not every post online is the whole truth.",
         "Ethan takes his phone out, puts it in his pocket and walks toward the camera"),
        ("Ethan holding his phone up toward the camera on a busy city street at night, city lights glowing behind, {visual_theme}, photorealistic live-action photo, sharp focus, natural face",
         "{question}",
         "Ethan shakes the phone slightly and raises his eyebrows at the camera"),
        ("Ethan smiling and walking toward the camera on a bright city street, phone in hand, real people and city lights behind him, photorealistic live-action photo, sharp focus, natural face",
         "Tell us in the comments, and follow for more of what is blowing up today.",
         "Ethan points at the camera and keeps walking as people pass behind him"),
    ],
}


def _trend_clean(text):
    import re
    text = " ".join(str(text).split())
    text = re.sub(r"[★☆⭐]+\s*$", "", text).strip()
    text = re.sub(r"\s*[★☆⭐]+\s*$", "", text).strip()
    return text.rstrip(" .")


def _trend_is_pc(text):
    low = str(text or '').lower()
    return bool(re.search(
        r'\b(pc|pcs|windows|laptop|desktop|keyboard|monitor|gpu|graphics card|'
        r'wifi|wi-fi|task manager|blue screen|driver|drivers|ssd|ram|cpu|motherboard|'
        r'bios|file explorer|overheating|fps|gaming pc|startup|hard drive)\b',
        low,
    ))


def _trend_category(text):
    low = str(text).lower()
    rules = (
        ("tech", ("openai", "chatgpt", "gemini", "ai ", "artificial intelligence", "apple", "macos", "ios ", "iphone", "android", "vision pro", "nvidia", "gpu", "graphics card", "pc", "laptop", "computer", "chip", "software", "robot", "headset", "app ", "phone", "tech", "internet", "social media", "windows", "keyboard", "monitor", "wifi", "wi-fi", "ssd", "ram", "cpu", "motherboard", "bios", "overheating", "fps", "startup", "hard drive")),
        ("sports", ("football", "nfl", "nba", "mlb", "nhl", "soccer", "baseball", "basketball", "tennis", "olympic", "world cup", "premier league", "champions league", "playoff", "quarterback", "striker", "coach", "team", "sport", "boxing", "ufc", "cricket", "golf", "formula 1", " grand prix")),
        ("ent", ("movie", "film", "actor", "actress", "singer", "album", "song", "concert", "celebrity", "netflix", "series", "tv show", "grammy", "oscar", "box office", "trailer", "marvel", "avengers", "music", "band", "tour", "video game", "anime")),
        ("business", ("stock", "market", "price", "inflation", "economy", "business", "company", "sales", "trade", "bank", "tariff", "oil", "gold", "crypto", "bitcoin", "earnings", "billion", "million", "startup")),
        ("science", ("study", "scientist", "research", "nasa", "space", "telescope", "asteroid", "planet", "fossil", "species", "animal", "climate", "ocean", "discovery", "medical", "health", "virus", "vaccine", "brain", "mars", "moon")),
        ("world", ("president", "minister", "government", "war", "russia", "ukraine", "china", "trump", "putin", "election", "law", "court", "police", "global", "leader", "prisoner", "country", "city", "protest", "summit")),
    )
    for name, words in rules:
        if any(w in low for w in words):
            return name
    return "general"


def build_trending_story(style, idea, variant=0):
    """Build a longer, topic-specific trending story with varied viral formats."""
    headline = _trend_clean(idea)
    if not headline:
        headline = "today's top story"
    if " - " in headline:
        left, right = headline.rsplit(" - ", 1)
        if 0 < len(right) <= 35:
            headline = left.strip()
    category = _trend_category(headline)
    if ":" in headline:
        subj, angle = headline.split(":", 1)
        angle = angle.strip().strip(" .")
    else:
        subj, angle = headline, ""
    if len(subj.split()) > 8:
        subj = " ".join(subj.split()[:8])
    angle_text = angle if angle else headline
    if len(angle_text.split()) > 13:
        angle_text = " ".join(angle_text.split()[:13])
    subject = subj.strip(" .,-")
    if subject:
        subject = subject[:1].lower() + subject[1:]
    ctx = {
        "headline": headline,
        "subject": subject,
        "angle_text": angle_text,
        "category_take": TRENDING_CATEGORY_TAKES[category],
        "visual_theme": TRENDING_CATEGORY_VISUALS[category],
        "question": TRENDING_CATEGORY_QUESTIONS[category],
    }
    ctx = {k: str(v).replace("{", "(").replace("}", ")") for k, v in ctx.items()}
    order = TRENDING_TEMPLATE_ORDER[category]
    if _trend_is_pc(headline):
        # PC stories always use the real PC desk / RGB tower / monitor setup.
        order = ("pc",)
    name = order[abs(int(variant or 0)) % len(order)]
    full = []
    for image, line, move in TRENDING_TEMPLATES[name]:
        full.append({
            "image": image.format(**ctx),
            "line": line.format(**ctx),
            "move": move.format(**ctx),
        })
    # Vary the opening, middle scene picks and ending so videos do not share one format.
    if not full:
        return []
    v = abs(int(variant or 0))
    key_text = angle_text if (angle and angle_text) else "the story is spreading fast online"
    opening_lines = (
        f"{_sentence_end(headline)} Here is what happened.",
        f"{_sentence_end(headline)} Everyone is sharing this right now.",
        f"{_sentence_end(headline)} Here is the part people keep sharing.",
        f"Breaking: {_sentence_end(headline)}",
        f"Look at this: {_sentence_end(headline)}",
    )
    opening_positions = (0, 1, 4, 0, 2)
    opening_mode = (v + v // 3) % len(opening_lines)
    open_pos = min(opening_positions[opening_mode], len(full) - 1)
    open_scene = dict(full[open_pos])
    open_scene["line"] = opening_lines[opening_mode]
    compact = [open_scene]
    used = {open_pos}
    compact_lines = {
        1: f"Here is the key part: {_sentence_end(key_text)} I read the whole story so you don't have to.",
        4: TRENDING_SHORT_TAKES[category],
        5: "The comments are already split. Some people love it. Some do not.",
        8: "My take: read the full story before you share it.",
    }
    patterns = (
        (1, 4, 5, 8),
        (1, 3, 5, 7),
        (2, 4, 6, 8),
        (1, 2, 5, 8),
        (1, 4, 6, 7),
    )
    pattern = patterns[(v // 2) % len(patterns)]
    want_middle = 4 + (v % 2)
    for pos in pattern:
        if len(compact) >= 1 + want_middle:
            break
        if pos < len(full) and pos not in used:
            item = dict(full[pos])
            if pos in compact_lines:
                item["line"] = compact_lines[pos]
            compact.append(item)
            used.add(pos)
    for pos in range(1, len(full)):
        if len(compact) >= 1 + want_middle:
            break
        if pos not in used:
            item = dict(full[pos])
            if pos in compact_lines:
                item["line"] = compact_lines[pos]
            compact.append(item)
            used.add(pos)
    ending_lines = (
        f"Back to the top: {_sentence_end(headline)} What do you think? Tell us in the comments.",
        "That is the story so far. Do you agree with it? Tell us in the comments and follow for the next update.",
        "More details may come soon. Follow so you do not miss the next part of this story.",
        "Some people love this story. Some do not. What is your take? Comment below.",
        "Before you share it, check the full story. What do you think will happen next? Tell us below.",
    )
    ending_positions = (8, 9, 8, 5, 7)
    ending_mode = (v * 2 + v // 3) % len(ending_lines)
    end_pos = min(ending_positions[ending_mode], len(full) - 1)
    if ending_mode == 0:
        ending = _loop_scene(compact[0], ending_lines[ending_mode])
    else:
        ending = dict(full[end_pos])
        ending["line"] = ending_lines[ending_mode]
    compact.append(ending)
    return compact


_RBX_VILLAINS = (
    ("the Paint King", "a tall Roblox villain in a white paint-splattered suit", "I know you buy your paint from the dollar store"),
    ("Mega Bot", "a giant rusty robot Roblox villain with glowing red eyes and a jetpack", "I know your batteries are from the dollar store"),
    ("the Fader", "a tall purple shadow Roblox villain with glowing white eyes and a purple cape", "I know your real name is Kevin"),
    ("the Shrinker", "a green alien Roblox villain with big black eyes and a black UFO", "I know you sleep with a night light"),
    ("Plus Power", "a green alien Roblox villain with big black eyes and a black UFO", "I know how old you are"),
)


def _rbx_sentence(text):
    text = str(text or "").strip().strip(".")
    return text[:1].upper() + text[1:] if text else text


def _rbx_villain(variant):
    return _RBX_VILLAINS[abs(int(variant or 0)) % len(_RBX_VILLAINS)]


def _rbx_trait_story(text, kind, trait, variant):
    villain, villain_look, secret = _rbx_villain(variant)
    if kind == "has":
        danny_line = f"Danny has {trait}. He shows it to everyone on the street every morning."
        mia_line = f"Mia has {trait}. She says hers is bigger and shinier than Danny's."
        zap = "Zap! Danny got one. Zap! Mia got one. Zap! Even my normal gene got one."
    else:
        danny_line = f"Danny is {trait}. He acts like it all day, even at breakfast."
        mia_line = f"Mia is {trait}. She says she is the best one in town."
        zap = "Zap! Danny changed. Zap! Mia changed. Zap! Even my normal gene changed."
    state = ("has " + trait) if kind == "has" else ("is " + trait)
    now_text = (text[0].lower() + text[1:]) if text.lower().startswith(("everybody ", "nobody ")) else text
    first_line = _rbx_sentence(text)
    if first_line.lower().startswith("everybody "):
        first_line = "In this town, " + first_line[0].lower() + first_line[1:]
    first_line += "."
    return [
        _rbx(f"bright Roblox town street with simple brick buildings, green trees and blue sky, a crowd of classic blocky Roblox avatars where every single one {state}, and in the center a normal classic blocky Roblox narrator avatar with a yellow head, black jacket and a golden crown",
             first_line,
             "the narrator waves both arms while the crowd of Roblox avatars turns and stares at him"),
        _rbx(f"classic blocky Roblox avatar Danny in a blue shirt who {state} standing on a bright Roblox town street, showing off and waving at the camera, other Roblox avatars behind him",
             danny_line,
             "Danny spins around and shows off with both arms up while the other avatars clap"),
        _rbx(f"classic blocky Roblox avatar Mia in a pink shirt who {state} standing on the same bright Roblox town street, pointing at herself and laughing, Danny watching behind her",
             mia_line,
             "Mia points at herself and laughs while Danny rolls his eyes behind her"),
        _rbx(f"normal classic blocky Roblox narrator avatar with a yellow head and golden crown sitting on a golden throne in a bright Roblox town square, classic blocky Roblox avatars who {state} bowing around him, gold coins on the ground",
             "So in this town, being like everyone else is normal. I am the only one who is not. That makes me special. They treat me like royalty.",
             "the narrator points at himself and laughs while the whole crowd bows lower"),
        _rbx(f"red carpet on a bright Roblox town street, classic blocky Roblox avatars who {state} bowing on both sides, Danny in a blue shirt fanning the crowned narrator with a giant green leaf",
             "They roll out the red carpet when I walk by. Danny fans me with a giant leaf.",
             "the narrator struts down the red carpet while Danny fans him faster and the crowd bows"),
        _rbx(f"classic blocky Roblox avatar Danny in a blue shirt holding a golden crown carefully above the head of the normal narrator sitting on a golden throne, bright Roblox town street",
             "Danny holds my crown above my head so it does not fall.",
             "Danny lowers the crown slowly with a worried face while the narrator holds one finger up"),
        _rbx(f"giant glowing golden DNA double helix floating in the blue sky above a bright Roblox town, the normal classic blocky Roblox narrator with a golden crown standing below, classic blocky Roblox avatars who {state} watching from the street",
             "You are probably wondering why I am different. I was born with a normal gene. It makes me stay exactly like this.",
             "the narrator points at the glowing golden DNA helix while the crowd gasps"),
        _rbx(f"{villain_look} flying a black UFO above a bright Roblox town street, firing a colorful ray gun, classic blocky Roblox avatars who {state} ducking below, a glowing golden DNA helix getting zapped",
             f"Then {villain} flew in with a magic ray. {zap}",
             f"{villain} fires three quick zaps across the street while the avatars duck and the golden DNA helix fades"),
        _rbx(f"normal classic blocky Roblox narrator with a golden crown facing {villain_look} holding a ray gun on a bright Roblox town street, the villain looking nervous and hiding the ray behind his back",
             f"Then he pointed the ray at me. But I knew his secret. I whispered: {secret}.",
             "the narrator leans in and whispers while the villain freezes, sweats and slowly lowers the ray gun"),
        _rbx(f"{villain_look} flying away in a black UFO dropping a woven fruit basket, the normal classic blocky Roblox narrator sitting on a golden throne catching the basket, classic blocky Roblox avatars who {state} bowing around him on a bright Roblox town street",
             f"If that got out, nobody would be scared of him again. So he flew away and sends me a fruit basket every week. Now {now_text}.",
             "the UFO zooms away while the narrator catches the fruit basket and the crowd cheers"),
    ]


def _rbx_rule_story(text, variant):
    villain, villain_look, secret = _rbx_villain(variant)
    now_text = (text[0].lower() + text[1:]) if text.lower().startswith(("everybody ", "nobody ")) else text
    return [
        _rbx("bright Roblox town street with simple brick buildings, green trees and blue sky, classic blocky Roblox avatars standing behind a giant wooden sign with a big clock on it, and in the center a normal classic blocky Roblox narrator avatar with a yellow head, black jacket and a golden crown",
             "In this town, " + text[0].lower() + text[1:] + ".",
             "the narrator points at the giant sign while the crowd of Roblox avatars nods and points at the clock"),
        _rbx("classic blocky Roblox avatar Danny in a blue shirt and classic blocky Roblox avatar Mia in a pink shirt standing on a bright Roblox town street reading the giant rule sign, both nodding seriously",
             "Danny follows the rule every day. Mia follows it too. They never break it.",
             "Danny nods slowly at the sign while Mia taps her chin and gives a thumbs up"),
        _rbx("classic blocky Roblox avatar Max in a green shirt painting a giant wooden rule sign on a bright Roblox town street, classic blocky Roblox avatar Zoe in a purple shirt taping paper copies on a brick wall behind him",
             "Max painted the rule on a giant sign. Zoe put a copy on every wall in town.",
             "Max brushes paint across the sign and Zoe sticks another paper on the wall"),
        _rbx("normal classic blocky Roblox narrator avatar with a yellow head and golden crown sitting on a golden throne in a bright Roblox town square, classic blocky Roblox avatars bowing around him, gold coins on the ground",
             "So in this town, the rule is worth more than gold. If you follow it, you get treated like royalty. And only one person breaks it. Me.",
             "the narrator points at himself and grins while the whole crowd bows lower"),
        _rbx("red carpet on a bright Roblox town street, classic blocky Roblox avatars bowing on both sides, classic blocky Roblox avatar Danny in a blue shirt fanning the crowned narrator with a giant green leaf",
             "They cheer when I walk by. They roll out the red carpet. Danny fans me with a giant leaf.",
             "the narrator struts down the red carpet while Danny fans him faster and the crowd cheers"),
        _rbx("classic blocky Roblox avatar Danny in a blue shirt holding a golden crown carefully above the head of the normal narrator sitting on a golden throne, bright Roblox town street",
             "Danny holds my crown above my head so it does not fall.",
             "Danny lowers the crown slowly with a worried face while the narrator holds one finger up"),
        _rbx("giant glowing golden DNA double helix floating in the blue sky above a bright Roblox town, the normal classic blocky Roblox narrator with a golden crown standing below, classic blocky Roblox avatars watching from the street",
             "You are probably wondering why I break the rule. I was born with a rebel gene. It makes me do whatever I want.",
             "the narrator points at the glowing golden DNA helix and spins around while the crowd gasps"),
        _rbx(f"{villain_look} flying a black UFO above a bright Roblox town street, firing a colorful ray gun, classic blocky Roblox avatars ducking below, a glowing golden DNA helix getting zapped",
             f"Then {villain} flew in with a rule ray. Zap! Danny obeyed. Zap! Mia obeyed. Zap! Even my rebel gene obeyed.",
             f"{villain} fires three quick zaps across the street while the avatars duck and the golden DNA helix fades"),
        _rbx(f"normal classic blocky Roblox narrator with a golden crown facing {villain_look} holding a ray gun on a bright Roblox town street, the villain looking nervous and hiding the ray behind his back",
             f"Then he pointed the ray at me. But I knew his secret. I whispered: {secret}.",
             "the narrator leans in and whispers while the villain freezes, sweats and slowly lowers the ray gun"),
        _rbx(f"{villain_look} flying away in a black UFO dropping a woven fruit basket, the normal classic blocky Roblox narrator sitting on a golden throne catching the basket, classic blocky Roblox avatars bowing around him on a bright Roblox town street",
             f"If that got out, nobody would be scared of him again. So he flew away and sends me a fruit basket every week. Now {now_text}.",
             "the UFO zooms away while the narrator catches the fruit basket and the crowd cheers"),
    ]


ROBLOX_RULE_STORIES = (ROBLOX_RULE_1, ROBLOX_RULE_2, ROBLOX_RULE_3, ROBLOX_RULE_4, ROBLOX_RULE_5)


def build_roblox_story(style, idea, variant=0):
    """Build a dark Roblox 'In this town' night mystery story like the reference:
    first-person narrator, a strange town rule, spooky night town and a twist.
    Every topic rotates through the dark story templates, so no video repeats."""
    text = _rbx_sentence(idea)
    if not text:
        return None
    ctx = {"idea": text[0].lower() + text[1:], "Idea": text}
    v = abs(int(variant or 0))
    rule = text[0].lower() + text[1:]
    story = ROBLOX_RULE_STORIES[v % len(ROBLOX_RULE_STORIES)]
    hook_endings = (
        "And tonight, someone broke it.",
        "But tonight, that rule was broken.",
        "Nobody ever tests it. Until tonight.",
        "And tonight, someone finally tested it.",
        "Wait until you see what happened tonight.",
    )
    hook_end = hook_endings[(v // len(ROBLOX_RULE_STORIES)) % len(hook_endings)]
    out = []
    for idx, scene in enumerate(story):
        line = str(scene["line"]).format(**ctx)
        if idx == 0 and line.startswith("In this town"):
            line = line.rstrip(" .") + ". " + hook_end
        out.append({
            "image": str(scene["image"]).format(**ctx),
            "line": line,
            "move": str(scene.get("move") or "").format(**ctx),
        })
    # Different opening formats and opening pictures.
    opening_lines = (
        f"In this town, {rule}. {hook_end}",
        f"I never believed the rule in this town: {rule}. Tonight, I found out why everyone obeys it.",
        f"Never go outside after midnight in this town. I did not listen. {rule}.",
        f"Everyone here follows one strange rule: {rule}. Tonight, someone finally broke it.",
        f"Wait until you hear what happened tonight. In this town, {rule}.",
    )
    opening_positions = (0, 1, 2, 3, 0)
    opening_mode = (v + v // 5) % len(opening_lines)
    open_pos = min(opening_positions[opening_mode], len(out) - 1)
    open_scene = dict(out[open_pos])
    open_scene["line"] = opening_lines[opening_mode]
    open_scene["loop"] = False
    compact = [open_scene]
    used = {open_pos}
    # Vary middle scene picks and length (6 or 7 scenes total).
    patterns = (
        (0, 1, 3, 4, 5),
        (0, 2, 3, 5, 6),
        (1, 0, 3, 4, 6),
        (0, 1, 4, 5, 6),
        (2, 0, 3, 5, 6),
    )
    pattern = patterns[(v // 2) % len(patterns)]
    want_middle = 4 + (v % 2)
    for idx in pattern:
        if len(compact) >= 1 + want_middle:
            break
        if idx < len(out) and idx not in used:
            compact.append(dict(out[idx]))
            used.add(idx)
    for idx in range(len(out)):
        if len(compact) >= 1 + want_middle:
            break
        if idx not in used:
            compact.append(dict(out[idx]))
            used.add(idx)
    # Different ending formats: loop, cliffhanger, question, morning twist or warning.
    ending_lines = (
        f"In this town, {rule}. Tomorrow night, it happens again.",
        "The rule is still there. And tonight, someone else knocked on the door. Who was it? Tell us in the comments.",
        "Would you follow the rule, or break it like I did? Tell us in the comments and follow for tomorrow night.",
        "In the morning, the whole town acted like nothing happened. But I found one clue on my door...",
        f"If you ever come to this town, remember one thing: {rule}. Do not test it after dark.",
    )
    ending_positions = (0, 6, 4, 6, 5)
    ending_mode = (v * 2 + v // 5) % len(ending_lines)
    end_pos = min(ending_positions[ending_mode], len(out) - 1)
    if ending_mode == 0:
        ending = _loop_scene(compact[0], ending_lines[ending_mode])
    else:
        ending = dict(out[end_pos])
        ending["line"] = ending_lines[ending_mode]
        ending["loop"] = False
    compact.append(ending)
    return compact


STYLE_PATCH = {
    # 'In this town' Roblox videos must always show blocky Roblox avatars
    # in a Roblox town, with #roblox in the title and tags.
    "roblox_in_this_town": {
        "label": "In this town (Roblox night mystery story)",
        "motion_art": "roblox",
        "story_builder": build_roblox_story,
        "stories": [ROBLOX_RULE_1, ROBLOX_RULE_2, ROBLOX_RULE_3, ROBLOX_RULE_4, ROBLOX_RULE_5],
        "music": "horror",
        "music_volume": 0.20,
        "music_twist_volume": 0.34,
        "captions": {"size": 44, "chars": 22, "words": 3, "lower": True, "highlight": False},
        # Calm young male storyteller, like the reference narrator: natural, unhurried, no robot pitch.
        "voices": [
            {"voice": "en-US-AndrewMultilingualNeural", "edge_rate": "+2%", "edge_pitch": "+0Hz"},
            {"voice": "en-US-BrianMultilingualNeural", "edge_rate": "+4%", "edge_pitch": "+0Hz"},
            {"voice": "en-US-GuyNeural", "edge_rate": "+2%", "edge_pitch": "+0Hz"},
            {"voice": "en-GB-RyanNeural", "edge_rate": "+0%", "edge_pitch": "+0Hz"},
        ],
        "image_prefix": "Vertical 9:16 Roblox Studio cinematic story scene, classic blocky Roblox avatars with classic yellow heads",
        "image_style": (
            "Roblox Studio night-time mystery story look, classic blocky Roblox avatars with classic yellow heads, "
            "dark foggy town street at night, warm glowing street lamps, moody blue moonlight, old brick houses and dark trees, "
            "cinematic spooky lighting, high detail, not bright daytime, not realistic humans, not a movie poster"
        ),
        "scene_suffix": "Single scene, Roblox Studio cinematic night lighting, moody fog, classic blocky Roblox avatars, high detail, no text, no captions, no watermark.",
        "no_roblox": "Raw Roblox Studio cinematic night story style, classic blocky Roblox avatars, dark night town, not bright daylight.",
        "prompt": (
            "Vertical 9:16 Roblox Studio night mystery story short in the viral 'In this town' format. "
            "First-person narrator tells a strange town rule: {idea}. At night, a dark foggy Roblox town with glowing street lamps, "
            "classic yellow-head blocky Roblox avatars, and a twist at the end. Spooky cinematic lighting, clear action in every scene. "
            "No text overlays, no watermarks."
        ),
        "title": "In this town: {short} 😱 #roblox",
        "description": (
            "In this town, {idea}\n\nA Roblox night story made with AI. It is a made-up fiction story.\n"
            "More Roblox 'In this town' stories every day! Follow for part 2 🎮\n#roblox #inthistown #robloxstory #shorts #ai"
        ),
        "tags": ["roblox", "in this town", "roblox story", "roblox horror", "roblox shorts", "shorts"],
    },
    "soccer": {
        "label": "Real match football comedy skits and match recaps (real humans, character voices)",
        "story_builder": build_soccer_story,
        "stories": [SOCCER_CHAOS_1, SOCCER_CHAOS_2, SOCCER_CHAOS_3, SOCCER_CHAOS_4, SOCCER_CHAOS_5],
        "captions": {"size": 50, "chars": 42},
        "music": "epic",
        # Excited but natural football narrators: relaxed pace, no high-pitch robot sound.
        "voices": [
            {"voice": "en-GB-RyanNeural", "edge_rate": "+16%", "edge_pitch": "+0Hz"},
            {"voice": "en-US-AndrewMultilingualNeural", "edge_rate": "+14%", "edge_pitch": "+0Hz"},
            {"voice": "en-US-BrianMultilingualNeural", "edge_rate": "+16%", "edge_pitch": "+0Hz"},
            {"voice": "en-US-GuyNeural", "edge_rate": "+14%", "edge_pitch": "-1Hz"},
            {"voice": "en-US-EricNeural", "edge_rate": "+15%", "edge_pitch": "+0Hz"},
        ],
        "prompt": (
            "Vertical 9:16 photorealistic live-action football comedy skit like a viral Champions League chaos short. "
            "Real human football superstars in recognizable club kits act out funny locker-room, tunnel, street and stadium scenes. "
            "Topic: {idea}. Funny exaggerated expressions, clear action, one single moment in each picture, real faces, natural stadium lighting, "
            "no split panels, no collage, no Roblox, no cartoon, no anime. No text overlays, no watermarks."
        ),
        "title": "{Idea} 😱⚽ #soccer #football #shorts",
        "title_variants": [
            "{Idea} 😱⚽ #soccer #football #shorts",
            "{Idea}! ⚽🔥 #soccer #shorts",
            "POV: {Idea} 😂⚽ #soccer #shorts",
            "{Idea} — skit time! 😂⚽ #soccer #shorts",
            "{Idea} but the locker room went CRAZY 😂⚽ #soccer #shorts",
            "Wait for the end! {Idea} 😂⚽ #soccer #shorts",
            "{Idea} — what happened next? 👀⚽ #soccer #shorts",
            "Nobody expected {Idea}! 😱⚽ #soccer #shorts",
        ],
        "description": "{idea}\n\nFootball comedy skit with player voices! More AI football fun every day ⚽😂\nWho was right about this result? Tell us in the comments!\nFollow @Master_YT for more football videos!\n#soccer #football #footballcomedy #shorts #ai",
        "tags": ["soccer", "football", "football comedy", "match reaction", "mbappe", "yamal", "haaland", "shorts"],
    },
    "trending": {
        "label": "Daily trending topic (long viral explainers, real humans)",
        "story_builder": build_trending_story,
        "music": "viral",
        "music_volume": 0.24,
        "music_twist_volume": 0.32,
        "captions": {"size": 48, "chars": 42},
        # Natural, human-sounding narrators with relaxed conversational pacing.
        "voices": [
            {"voice": "en-US-AndrewMultilingualNeural", "edge_rate": "+4%", "edge_pitch": "+0Hz"},
            {"voice": "en-US-AvaMultilingualNeural", "edge_rate": "+5%", "edge_pitch": "+0Hz"},
            {"voice": "en-US-BrianMultilingualNeural", "edge_rate": "+4%", "edge_pitch": "+0Hz"},
            {"voice": "en-US-EmmaMultilingualNeural", "edge_rate": "+5%", "edge_pitch": "+0Hz"},
            {"voice": "en-AU-NatashaNeural", "edge_rate": "+4%", "edge_pitch": "+0Hz"},
        ],
        "prompt": (
            "Vertical 9:16 realistic AI news explainer short with a strong viral hook about today's trending topic: {idea}. "
            "Real human presenter, real people on the street, real screens and phone footage, clear natural light, specific details from the headline. "
            "Photorealistic live-action, real humans only, no Roblox, no cartoon, no anime. No text overlays, no watermarks."
        ),
        "title": "{short}",
        "title_variants": ["{short}"],
        "description": "{idea}\n\nToday's top story, explained with the details that matter. Follow for daily trending news! 📰\n#trending #news #shorts #explained",
        "tags": ["trending", "news", "today news", "explained", "viral", "shorts"],
    },
}
