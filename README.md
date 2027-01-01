# school_year_calendar_app
An app for the school year calendar

## goat-game

`goat-game/index.html` is a start page for thirteen comedy games:

- `goat.html`, *Marjorie ruins the fair*: goat chaos on four maps, with one- and two-player modes and an outfit studio.
- `tumbledown.html`, *Tumbledown*: throw the furniture out of three houses, then flatten them, while cars pass and visitors ring the doorbell. One or two people on a keyboard, plus controllers or robot helpers.
- `walrus.html`, *Pay the Walrus*: a wobbly custard pudding does 45 odd jobs across five towns, borrows any vehicle, knocks over fences and traffic lights, and buys homes.
- `hole.html`, *The Hole Truth*: steer a growing hole through six places while a mole explains it in court; her fibs change the level.
- `jelly.html`, *Last Jelly Standing*: a wobbly party brawl for one or two players and computer rivals, on five maps full of things that squash you.
- `heist.html`, *The Great Plunger Robbery*: four stripy burglars fight over cash with silly weapons on four maps with lasers and a shark, then race for the door.
- `teapot.html`, *The Runaway Teapot*: a small crew chops, digs and lays track in front of a train pulled by a boiling teapot, station after station.
- `battle.html`, *The Battle of Floppington*: set up two floppy armies, from cavemen to cow catapults and mammoths, and watch them fight. Buy an army to beat the computer and earn prize money, or set up both sides for free.
- `cat.html`, *Not My Vase*: a cat swats everything it can reach onto the floor, in three places. The owner only gives chase once something breaks.
- `sprout.html`, *The Overdue Sprout*: a top-down adventure. A brussels sprout rips up letters about a very late library book, helps silly villagers, and fetches four lost books from the woods, a barn, a goose bank and a bunker, each guarded by a daft boss.
- `book.html`, *The Obliging Book*: a paper cut-out typing game. Whatever you type comes to life, described any way you like ("a pizza with legs, butterfly wings, a giant mouth and a top hat"), and helps to solve ten silly problems, each with at least three answers. There is also a blank page to make anything on, and a microphone button for saying it instead of typing. Press Fight to make two of your things have a silly fight.
- `leap.html`, *Boing Bowl*: a block-headed player jumps up eight giant steps, takes lucky blocks from big football players, carries them to a square walled base and spins them for 32 real football players, shown as toy figures, from common to OG. Players earn money for stronger legs, and can be renamed. Four computer rivals have bases too: you can steal from them, and they can steal from you.
- `house.html`, *Bish Bash Build*: buy walls, roofs and furniture, build any house with a floor, walls, a door, a roof and a bed, then live in it. Players deliver parcels for money and help people who have nowhere to live. Three special names start with a glass mansion, a roller coaster and three sports cars.

Each game has a short how-to-play video (`goat-game/<game>.mp4`) that the start page shows when the game is opened. A Video button in each game plays it again.

A British voice reads the games aloud (`goat-game/voice.js`). Its recordings are `voice-<page>.mp3`, with the place of each line in `voice-<page>.json`; if the wording in a game changes, new lines fall back to the device's own voice until they are recorded. The recordings were made with the Kokoro speech model (Apache 2.0).

Serve the folder or open the page in a browser with an internet connection (the games load three.js and fonts from a CDN).
