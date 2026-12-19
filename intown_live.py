# -*- coding: utf-8 -*-
"""Photorealistic live-action 'In this town' comedy skits.

Real human actors in a small town, funny dialogue with different character
voices, and a clear action in every scene, like viral AI live-action skits.
Each scene has: image prompt, spoken line, one clear action, optional voice.
"""

NARRATOR_VOICES = [
    {"voice": "en-US-AndrewMultilingualNeural", "edge_rate": "+4%", "edge_pitch": "+0Hz"},
    {"voice": "en-US-BrianMultilingualNeural", "edge_rate": "+4%", "edge_pitch": "+0Hz"},
    {"voice": "en-US-EricNeural", "edge_rate": "+6%", "edge_pitch": "+0Hz"},
]
BUDDY = {"voice": "en-US-GuyNeural", "edge_rate": "+10%", "edge_pitch": "+0Hz"}
GIRL = {"voice": "en-US-AvaMultilingualNeural", "edge_rate": "+8%", "edge_pitch": "+0Hz"}
NEIGHBOR = {"voice": "en-US-EmmaMultilingualNeural", "edge_rate": "+8%", "edge_pitch": "+0Hz"}
OLDMAN = {"voice": "en-GB-RyanNeural", "edge_rate": "+0%", "edge_pitch": "+0Hz"}
MAYOR = {"voice": "en-US-ChristopherNeural", "edge_rate": "+6%", "edge_pitch": "+0Hz"}

MILO = "Milo, a 22-year-old real human guy with short brown hair wearing a black hoodie"
DANNY = "Danny, a 24-year-old real human guy with curly dark hair wearing a red hoodie"
MIA = "Mia, a 23-year-old real human woman with long blond hair wearing a green jacket"
SARA = "Sara, a 30-year-old real human woman with a brown ponytail wearing a yellow hoodie"
GORDON = "Gordon, a 65-year-old real human man with a grey mustache wearing a blue apron"
MAYOR_MAN = "the mayor, a 50-year-old real human man with grey hair wearing a grey suit and red tie"


def _s(image, line, move, voice=None):
    return {"image": image, "line": line, "move": move, "voice": voice}


INTOWN_LIVE_1 = [
    _s(f"cinematic medium shot of {MILO} on a sunny small-town main street, pointing at the camera with a big grin, brick shops and parked cars behind him, shallow depth of field",
       "In this town, {idea}.",
       "Milo spreads both arms wide, turns to the side and points at the quiet street behind him"),
    _s(f"{MILO} walking down a sunny small-town sidewalk while two real human neighbors in casual clothes nod slowly behind him, funny suspicious faces, brick houses and green trees",
       "Everybody here follows the rule like it is completely normal. I never did.",
       "Milo walks toward the camera while the two neighbors behind him nod and glance at each other"),
    _s(f"close-up of {DANNY} leaning on a blue mailbox on a sunny small-town street, laughing hard, with {MILO} in the foreground, funny comedy faces",
       "Come on, Milo. It's just a town rumor. Nothing is going to happen.",
       "Danny throws his head back laughing and waves one hand at Milo", BUDDY),
    _s(f"{MILO} sneaking down a dark small-town street at night holding a bright flashlight, sneaky funny face, warm street lamps and fog behind him, cinematic night lighting",
       "That's what I thought too. So last night, I finally tested it.",
       "Milo switches on the flashlight, tiptoes forward and looks around the dark street"),
    _s(f"{MILO} standing in the middle of a dark small-town street at night with his arms raised, checking his wristwatch, dramatic street lamp light and fog, cinematic",
       "I did it at midnight. For one whole minute, nothing happened.",
       "Milo looks at his watch, then spins around nervously with both hands on his head"),
    _s(f"close-up of {MIA} standing on a house porch at night with wide eyes and an open mouth, pointing at {MILO} on the dark street, warm porch light, cinematic comedy",
       "Milo! Stop! You are not supposed to do that!",
       "Mia runs off the porch waving both arms above her head and shouting at Milo", GIRL),
    _s(f"extreme close-up of {MILO} at night, eyes wide and mouth open in panic, dark street and street lamp behind him, funny scared face, dramatic lighting",
       "Wait... it's actually real?!",
       "Milo jumps back, grabs his own hoodie and stares down the dark street"),
    _s("an old man neighbor with grey hair in a plaid shirt on a porch at night, holding a flashlight and laughing at Milo in a black hoodie on the sidewalk, warm porch light, cinematic comedy",
       "Of course it's real, kid. We all did it once. We just never talk about it.",
       "the old man leans on the porch rail laughing and points his flashlight at Milo", OLDMAN),
    _s(f"{DANNY} jumping out from behind a green hedge at night holding a smartphone up to the camera and laughing, with shocked {MILO} beside him, street lamp light",
       "I got the whole thing on video! This is going straight online!",
       "Danny holds the phone high above his head, jumps up and laughs harder", BUDDY),
    _s(f"{MILO} pulling his hood over his face with both hands on a dark small-town street at night, Danny in a red hoodie laughing behind him, cinematic comedy lighting",
       "So now the whole town has seen me break the rule.",
       "Milo pulls his hood over his face, turns away and walks quickly out of frame"),
    _s(f"{MILO} standing on a sunny small-town street shrugging and smiling at the camera, bright daylight, brick shops behind him, funny friendly face",
       "In this town, {idea}. Lesson learned. {cta}",
       "Milo shrugs with both hands up, laughs and points at the camera"),
]

INTOWN_LIVE_2 = [
    _s(f"cinematic medium shot of {MILO} standing in front of a red brick town hall on a sunny morning, pointing at the camera with a smirk, small-town square behind him, shallow depth of field",
       "In this town, {idea}.",
       "Milo grins, points at the town hall behind him and shakes his head"),
    _s(f"{MILO} walking past a big wooden sign in front of a red brick town hall on a sunny day, looking annoyed, real human people in the background, small-town street",
       "My whole life, the town hall put that rule on a giant sign. Everybody obeyed it.",
       "Milo stops, glares up at the sign and crosses his arms"),
    _s(f"{MAYOR_MAN} standing on the steps of a red brick town hall holding a megaphone, real human townspeople watching in front of him, sunny morning, funny serious face",
       "Listen up, everybody! {Idea} is a serious town rule. Do not test it!",
       "the mayor shakes one finger at the crowd and points at the sign behind him", MAYOR),
    _s(f"close-up of {MILO} on a sunny small-town street with arms crossed, rolling his eyes and smirking at the camera, town hall behind him",
       "Sure, Mayor. Whatever you say.",
       "Milo rolls his eyes, smirks at the camera and walks away"),
    _s(f"{MIA} and {MILO} sitting in a small-town diner booth by the window, Mia leaning in and whispering with a grin, milkshakes on the table, warm daylight",
       "They say one kid broke the rule last year. He disappeared for a whole afternoon.",
       "Mia leans across the table, wiggles her fingers like a ghost and laughs", GIRL),
    _s(f"{MILO} running up the steps of a red brick town hall at night holding a flashlight, dark small-town square, dramatic night lighting, funny sneaky face",
       "So I went to test it myself at midnight.",
       "Milo climbs the town hall steps and shines his flashlight on the big wooden sign"),
    _s(f"{MILO} standing on the steps of a red brick town hall at midnight with a shocked face, the big bell above him swinging, dramatic street lamp light and fog",
       "I did it. Then the town hall bell rang once. My heart stopped.",
       "Milo jumps in the air as the bell swings overhead and the lights flicker"),
    _s(f"{MAYOR_MAN} storming out of the town hall doors at night holding a coffee mug, staring in shock at Milo in a black hoodie on the steps, bright doorway behind him",
       "Milo! What are you doing out here at midnight?!",
       "the mayor drops his coffee mug and points at Milo with a shaking hand", MAYOR),
    _s(f"close-up of {MILO} at night on the town hall steps with both hands up in the air, scared funny face, dark street and town hall behind him",
       "I froze. I thought I was in big trouble.",
       "Milo holds both hands up in the air and slowly backs down one step"),
    _s(f"{MAYOR_MAN} laughing loudly and patting Milo in a black hoodie on the shoulder on the town hall steps at night, warm doorway light, funny friendly faces",
       "Relax, kid. I tested that rule back in 1998. I just don't believe it myself.",
       "the mayor laughs, wipes his eye and pats Milo on the shoulder", MAYOR),
    _s(f"{MILO} and {MAYOR_MAN} standing on the town hall steps at night laughing, Milo pointing at the mayor and the camera, warm doorway light, comedy movie still",
       "In this town, {idea}. Even the mayor doesn't follow the rule. {cta}",
       "Milo laughs and points at the mayor, then points at the camera"),
]

INTOWN_LIVE_3 = [
    _s(f"cinematic medium shot of {MILO} outside a small-town diner on a sunny day, pointing at the camera with a grin, red booths behind the window, parked cars on the street, shallow depth of field",
       "In this town, {idea}.",
       "Milo points at the diner behind him, grins and waves at the camera"),
    _s(f"{MIA} sitting in a red diner booth with a milkshake, leaning forward and pointing a spoon at {MILO} across the table, bright window light, funny teasing face",
       "There's no way you'll break the rule, Milo. Danny tried once and nobody saw him for a day.",
       "Mia stirs the milkshake and points her spoon across the table at Milo", GIRL),
    _s(f"{DANNY} in the same red diner booth waving both hands to stop {MILO}, scared funny face, milkshakes and fries on the table, bright window light",
       "Don't do it, man. My cousin broke the rule and his hair turned white.",
       "Danny waves both hands across the table and shakes his head fast", BUDDY),
    _s(f"{MILO} standing up in the red diner booth laughing and slamming his hand on the table, Mia and Danny watching, bright daylight, funny confident face",
       "You guys are making this up. I'll break the rule right now.",
       "Milo stands up, slams the table with one hand and grins at his friends"),
    _s(f"{MILO} stepping out of the small-town diner onto a sunny sidewalk with arms spread wide, confident funny face, diner door and window behind him, daylight",
       "It's just a town rule. What's the worst that could happen?",
       "Milo spreads his arms wide and walks confidently down the sidewalk"),
    _s(f"{MILO} in the middle of a sunny small-town sidewalk turning around with wide eyes, real human neighbors frozen in place behind him, parked cars and shops, weird funny moment",
       "Okay, that's weird. Why did everybody stop moving?",
       "Milo turns in a full circle with his arms out as the street behind him goes still"),
    _s(f"{MIA} running out of the diner door with a phone in her hand, mouth wide open and pointing at Milo in the foreground, sunny sidewalk, funny shocked face",
       "Milo! Look at your hair!",
       "Mia runs out of the diner and points at Milo's head with her phone", GIRL),
    _s(f"close-up of {MILO} on the sunny sidewalk holding his phone up to his face, grabbing his own white hair with his other hand, panicked funny expression",
       "My hair! It's white! It actually turned white!",
       "Milo grabs at his hair, stares at his phone camera and spins around"),
    _s(f"{DANNY} leaning back against the diner wall on a sunny sidewalk, laughing so hard he kicks his feet, with {MIA} laughing beside him, funny comedy scene",
       "I told you! I told you!",
       "Danny slides down the diner wall laughing and kicks his feet in the air", BUDDY),
    _s(f"{MILO} on the sunny sidewalk pulling his black hood up over his white hair with both hands, glaring at laughing Mia and Danny beside him, funny annoyed face",
       "Very funny. Both of you knew this whole time, right?",
       "Milo pulls his hood up over his head, folds his arms and glares at his friends"),
    _s(f"{MILO} on the sunny small-town sidewalk with his hood up, shrugging and smiling at the camera, diner behind him, bright daylight, funny friendly face",
       "In this town, {idea}. My hair comes back tomorrow... I hope. {cta}",
       "Milo shrugs with his hood up, laughs and points at the camera"),
]

INTOWN_LIVE_4 = [
    _s(f"cinematic medium shot of {MILO} outside a small-town corner shop on a sunny morning, holding a paper bag and pointing at the camera, shop window full of jars behind him, shallow depth of field",
       "In this town, {idea}.",
       "Milo lifts the paper bag, grins and points at the corner shop behind him"),
    _s(f"{MILO} walking out of a small-town corner shop on a sunny morning holding a paper bag, looking at the camera with a curious face, brick shop wall and green trees",
       "Everybody buys the same thing here every morning. They never ask why.",
       "Milo walks out of the shop, stops and looks back through the shop window"),
    _s(f"{GORDON} standing behind the counter of a small-town corner shop with jars and shelves behind him, sliding a paper bag across the counter and smiling, warm shop light",
       "Morning, Milo! One bag of flour and one jar of pickles. Same as your dad.",
       "Gordon slides the paper bag across the counter and gives a friendly nod", OLDMAN),
    _s(f"{MILO} leaning on the wooden counter of a small-town corner shop, raising an eyebrow at {GORDON} behind the counter, jars and shelves around them, warm light",
       "You know about the rule, right? Does it actually work?",
       "Milo leans on the counter with one elbow and narrows his eyes at Gordon"),
    _s(f"{GORDON} leaning forward on the corner shop counter with a big grin, pointing at an old yellowed paper on a fridge behind him, {MILO} watching from the front",
       "Work? Kid, I invented it. I put it on the shop fridge in 2004 so nobody touches my pickles.",
       "Gordon taps the old paper on the fridge and winks at Milo", OLDMAN),
    _s(f"{MILO} inside the small-town corner shop pointing at the old paper on the fridge and laughing out loud, {GORDON} smiling behind the counter, jars and shelves",
       "Wait, really? The whole town followed a pickle rule?",
       "Milo points at the paper on the fridge, bends over laughing and slaps his knee"),
    _s(f"{GORDON} behind the corner shop counter shrugging and eating a pickle from a big jar, {MILO} watching with a grin, jars and shelves behind them, warm shop light",
       "Nobody reads old paper. I just kept adding rules. Now everyone is scared of nothing.",
       "Gordon shrugs, eats a pickle and pushes the jar toward Milo", OLDMAN),
    _s(f"a shocked real human woman with brown hair in a purple coat standing inside the corner shop door holding a pickle jar, mouth wide open, jars and shelves behind her",
       "Gordon! You mean I've been keeping my dishes in the bath for nothing?!",
       "the woman holds up the pickle jar, gasps and stamps one foot", NEIGHBOR),
    _s(f"{GORDON} behind the corner shop counter laughing and wiping it with a cloth, the shocked woman in a purple coat in front, {MILO} laughing beside her, warm light",
       "Sorry, Mrs. Parker. To be fair, your dishes were never cleaner.",
       "Gordon laughs, wipes the counter and raises both hands in apology", OLDMAN),
    _s(f"{MILO} standing at the corner shop counter taking a pickle out of the jar with a big grin, {GORDON} and the woman in a purple coat laughing behind him, warm shop light",
       "So the town rule was just a shop joke this whole time.",
       "Milo takes a pickle from the jar, holds it up and takes a big bite"),
    _s(f"{MILO} on the sunny small-town sidewalk in front of the corner shop holding a pickle and smiling at the camera, bright daylight, shop window behind him",
       "In this town, {idea}. Now I need a new rule. {cta}",
       "Milo takes another bite of the pickle, laughs and points at the camera"),
]

INTOWN_LIVE_5 = [
    _s(f"cinematic medium shot of {MILO} holding a folding lawn chair on a sunny small-town street, pointing at the camera with a grin, houses and green lawns behind him, shallow depth of field",
       "In this town, {idea}.",
       "Milo lifts the lawn chair, grins and points at the quiet street behind him"),
    _s(f"{SARA} watering flowers in her front yard on a sunny small-town street, waving a watering can at {MILO} on the sidewalk, houses and green lawns behind them",
       "Milo, don't forget the rule tonight. It's Tuesday.",
       "Sara waves the watering can at Milo and points at the street sign", NEIGHBOR),
    _s(f"{MILO} standing on a sunny small-town sidewalk holding up a twenty-dollar bill and grinning at {SARA} by her fence, houses and lawns behind them",
       "You really believe that rule, Sara? I'll bet you twenty bucks it's fake.",
       "Milo holds up the twenty-dollar bill and waves it at Sara"),
    _s(f"{SARA} leaning on a white fence with a smirk and shaking hands with {MILO} over it, sunny small-town street, houses and green lawns behind them",
       "Deal. If it's real, you mow my lawn for a month.",
       "Sara shakes Milo's hand through the fence and laughs", NEIGHBOR),
    _s(f"{MILO} sitting in a folding lawn chair in the middle of a dark small-town street at night holding a soda can, checking his watch, street lamp light and fog",
       "Midnight. One test. Easy money.",
       "Milo sits in the lawn chair, checks his watch and taps the soda can"),
    _s(f"{SARA} standing on her porch at night in a yellow hoodie holding a flashlight, watching {MILO} in a lawn chair down the street, warm porch light, cinematic",
       "Keep watching, Milo. It's coming.",
       "Sara shines the flashlight up the empty street and grins", NEIGHBOR),
    _s(f"{MILO} standing up from the lawn chair in the middle of a dark small-town street at night, holding a soda can and pointing down the empty road, confused funny face",
       "Wait. It's midnight, Sara. Nothing happened. Pay up.",
       "Milo stands up, spins around pointing at the empty street and shakes the can"),
    _s(f"{SARA} on her porch at night laughing and pointing at the soda can in Milo's hand, warm porch light, dark street and houses behind her, funny face",
       "Look at your soda can. It's empty already, and you haven't touched it.",
       "Sara points at the soda can and laughs so hard she holds her stomach", NEIGHBOR),
    _s(f"{MILO} in the middle of a dark small-town street at night staring at a soda can on the ground with his mouth wide open, both hands on his head",
       "What? It was full thirty seconds ago!",
       "Milo screams, drops the can on the ground and jumps back from it"),
    _s(f"{SARA} walking across her front lawn at night pushing a lawnmower toward {MILO} in a black hoodie, holding out her hand, warm porch light, funny confident face",
       "My grass is getting long, Milo. I'll take that twenty too.",
       "Sara pushes the lawnmower toward Milo and holds out her open hand", NEIGHBOR),
    _s(f"{MILO} on a sunny small-town lawn pushing a lawnmower and waving at the camera, {SARA} laughing on the porch behind him, bright daylight, funny face",
       "In this town, {idea}. And now I'm on lawn duty. {cta}",
       "Milo pushes the lawnmower across the lawn, laughs and waves at the camera"),
]

INTOWN_STORIES = (INTOWN_LIVE_1, INTOWN_LIVE_2, INTOWN_LIVE_3, INTOWN_LIVE_4, INTOWN_LIVE_5)


def build_intown_live_story(style, idea, variant=0):
    """Build one photorealistic live-action 'In this town' comedy skit."""
    text = str(idea or "").strip().strip(".")
    if not text:
        return None
    rule = text[:1].lower() + text[1:]
    title_idea = text[:1].upper() + text[1:]
    v = abs(int(variant or 0))
    hook_lines = (
        "In this town, {idea}. And nobody ever talks about it.",
        "In this town, {idea}. Everybody acts like it is totally normal.",
        "In this town, {idea}. I never believed it. Until last night.",
        "In this town, {idea}. Sounds fake, right? Watch this.",
        "In this town, {idea}. Wait until you see what happened.",
    )
    ctas = (
        "Would you test the rule? Tell us in the comments.",
        "Would you follow the rule or break it? Tell us in the comments.",
        "What would you do? Tell us in the comments.",
        "Follow for tomorrow's town rule.",
        "Would you dare try it? Tell us in the comments.",
    )
    story = INTOWN_STORIES[v % len(INTOWN_STORIES)]
    ctx = {
        "idea": rule,
        "Idea": title_idea,
        "cta": ctas[(v // len(INTOWN_STORIES)) % len(ctas)],
    }
    out = []
    for scene in story:
        out.append({
            "image": str(scene["image"]).format(**ctx),
            "line": str(scene["line"]).format(**ctx),
            "move": str(scene.get("move") or "").format(**ctx),
            "voice": scene.get("voice"),
        })
    if out:
        out[0]["line"] = hook_lines[v % len(hook_lines)].format(**ctx)
    return out


INTOWN_LIVE_STYLE = {
    "label": "In this town (live-action comedy skit)",
    "story_builder": build_intown_live_story,
    "motion_art": "human",
    "category_id": "23",
    "music": "playful",
    "music_volume": 0.16,
    "music_twist_volume": 0.24,
    "captions": {"size": 44, "chars": 22, "words": 3, "lower": True, "highlight": False},
    "voices": NARRATOR_VOICES,
    "image_prefix": "Vertical 9:16 photorealistic live-action comedy movie still",
    "image_style": (
        "Real human actors with realistic faces and bodies, natural skin, cinematic film lighting, "
        "shallow depth of field, funny exaggerated expressions, modern small-town street with brick shops, "
        "houses and parked cars, high detail, no Roblox, no blocky body, no cartoon, no anime, not an illustration"
    ),
    "scene_suffix": (
        "Single scene, photorealistic live-action movie still, real human people, cinematic lighting, "
        "high detail, no text, no captions, no watermark."
    ),
    "no_roblox": "Photorealistic live-action real people only, funny comedy skit, no Roblox, no blocky body, no cartoon, no anime.",
    "prompt": (
        "Vertical 9:16 photorealistic live-action comedy skit short in the viral 'In this town' format. "
        "Real human people act out a funny town rule: {idea}. Funny dialogue, big expressions, cinematic lighting, "
        "clear action in every scene. No text overlays, no watermarks."
    ),
    "title": "In this town: {short} 😂 #intown",
    "title_variants": [
        "In this town: {short} 😂 #intown #shorts",
        "POV: in this town, {short} 😂 #intown #shorts",
        "You won't believe this town rule: {short} 😂 #intown #shorts",
        "Wait... in this town, {short} 😂 #shorts",
    ],
    "description": (
        "In this town, {idea}\n\n"
        "A live-action comedy skit made with AI. It is a made-up fiction story.\n"
        "More 'In this town' comedy every day! Follow for part 2 😂\n"
        "#intown #comedy #skit #shorts #ai"
    ),
    "tags": ["in this town", "town rule", "comedy skit", "funny skit", "ai comedy", "shorts"],
    "video_min_seconds": 55,
    "video_max_seconds": 75,
}
