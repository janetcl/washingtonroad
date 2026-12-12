# Transcript — Jobye Karmaker, Approaching Modular Vegetation in Games

- Video: https://www.youtube.com/watch?v=NuBMKTFLBFE
- Title (yt-dlp): Jobye Karmaker - Approaching Modular Vegetation in Games
- Uploader: Digital Dragons; upload date 2019-06-04; duration 44:23
- Speaker bio (description): Jobye-Kyle Karmaker, Senior Environment Artist, 9+ years; Source Engine mods, Ubisoft Toronto (Rainbow Six, Splinter Cell, Far Cry), Monolith Productions (Middle-earth: Shadow of War), then Respawn Entertainment (Star Wars Jedi: Fallen Order). Talk: the modular approach to Shadow of War's five open-world levels as the sole dedicated vegetation content artist — Trees, Gameplay Bushes & Ground Foliage end to end, pros & cons, room for improvement, tips and tricks, key takeaways for building a vegetation pipeline.
- Source captions: YouTube automatic captions, English (Original), downloaded 2026-11-26 via yt-dlp + youtube-transcript-api (1,173 segments, 8,455 words).
- Format below: paragraph text joining caption segments in order (new paragraph about every 8 segments or after a >2s pause). Caption wording is preserved, including errors — e.g. SpeedTree appears as "speech tree/Petrie", Monolith as "Manos/Mollet", Respawn as "respond", tris as "tries", LODs as "LEDs", dimmer as "dinner". See karmaker-method.md for the full correction table. Do not quote garbled names or numbers as settled fact without checking that file.
- Timing: segment timestamps were captured in the companion timestamped transcript delivered with this skill's source artifacts (transcript_timestamped.txt / transcript_raw.json / .srt). Verified beats from caption segment starts (navigation only): opens 00:36; joined Monolith 05:37; why modular 07:11; reference/style sheets 10:33; bark workflow 12:01 (root-displacement tip 14:58); leaves 15:35, clusters 18:35; gameplay bushes 21:52; ground foliage 27:11; propagation 29:40; terrain tuning 30:49; four takeaways listed 32:57 ("work in passes" detailed 35:48–37:03); closing pride statement 38:46; Q&A 42:19.

---

[Music]

[Music] you [Applause] [Music]

okay uh yeah well I'm Joe be my first talk ever gamedev so this is kind of crazy [Applause] [Music]
hopefully everyone's not too hung over from the party yesterday but uh let's go so I'll be talking
about approaching

modular vegetation in games through might work on shadow of war which kind of came out back in 2017
and I've in so I'll be broken down into like three parts a bit of an intro first about me about like
the team and like the state of the project when I join the the team a second part will be just
talking about

the overall module approach and why I did that and then kind of break it down for trees for game
play bushes for ground foliage and kind of key takeaways from that and for the conclusion just rough
conclusion in links and Q&A at the end and along the way I'll talk a lot about just

random pros and cons with any of the methods I'm outlining just goes like no solutions perfect
really and there's always room for improvement and then also I'll have a bunch of random hot tips as
well that uh kind of stole from Jane Inge from her Judy C talk which always always kind of funny so
yeah dive

in I'm a 9-year games industry veteran I'm also have mostly worked in triple-a currently I respond
entertainment working on Star Wars Jedi fallen order before that I was at monolith for a year and a
half shipping shadow war and then Ubisoft Toronto for five years working a whole bunch of titles an
open-world

single-player linear games as well so yeah worked on several titles and I kind of like worked on
productions back-to-back essentially because yeah the first time I touched the pre-production
properly if it was on Star Wars actually before that's been like just production of production so I

kind of approach things like a bit more pragmatically and try to kind of keep the big picture in
mind and just knowing like okay we have that ship date we gotta like always be shipping so that's
how I approached most things roughly and then as for vegetation I touched that for the first time on
Far Cry primal so

kind of like in the middle of my career it was like the first time I touch my vegetation like
professionally so we had great kind of like mentoring from our counterparts and UB Montreal they
kind of gave us like a crash course on SpeedTree wonderful pipeline so that was like norm

helpful we got to speed like really quick and then after eventually I moved over to Seattle shadow
of war I would monolith and I just wanted to carry over a lot of that knowledge there because they
want to really improve all the vegetation so the team was a bit of a lie like there was no
vegetation team

really I was like the only content artist that was dedicated to vegetation in the game so that was
kind of crazy daunting so I touched everything from like modeling and texturing to of them the
technical setup and technical profiling for optimization and all that and then also propagating it
across the

world so I didn't have a team but I definitely had a lot of support along the way from different
departments and like a bunch of different people that I could steal their time away from so lots of
like tech art support programming support like classified support all that so big shout out to all
these people

that helped out in one way or another not going to list all of them and so who here's played shadow
for a week wait raise your hands cool Oh roughly more than I thought so a bit of a refresher and
then for those that have in this kind of gives you a bit of an overview one of our trailers before
the end

[Music]

[Music]

[Music] death calls to you again Ranger [Music] do we bring this water there

[Music] [Applause]

[Applause]

[Applause] yeah that was a game so that came out back in 2017 was a lawyer hangs video game this was
pretty fun project to work on overall so I joined Manos productions back in February 2016 and that
was pretty much mid production that started about six months before that and when I

joined they were just wrapping up their vertical slice kind of reveal demo for the game that was
going to come out a few months later so they really only had like one portion of the world that was
kind of like carted up and like kind of almost shippable quality so there was like an initial pass
on vegetation and

all that but everything else was pretty much blank so like I said I was kind of rolling off of
primal back then so yeah I just want to carry a lot of over a lot of my vegetation knowledge and try
to adapt it to their workflow in pipeline and engine so yeah I had the kinda like that crazy mandate
of like basically

building all the vegetation for like five of their open worlds in like twelve months just on my own
so the house itself was pretty daunting and then the team had like a big desire to improve on the
vegetation because their previous game just I'd like to open world maps and one of them actually had
like a

bunch of vegetation the other people's pretty sparse and then they invested in a lot of tech to kind
of help that along in terms like wind systems and like some like foliage instancing tech so I'll
talk about all that on the way and so yeah to give you an idea of where I start we started when I
joined most of

the maps look like this so just all block out like there was the beginning of trees that like tech
artists had just like kind of pumped out to test the put their rough pipeline for the vegetation but
there wasn't too much there so yeah and then after we ended up with this that really so pretty big
difference and

yeah we'll just talk about how we got there so why the modular approach that the timeline kind of
demanded it like the 12 months was it kind of crazy so I just need something that was like flexible
and that also that I knew just because I was coming from Far Cry so I want to

leverage that and try to adapt it as best as I could to their engine and so the key difference with
that versus like standard vegetation workflows is that you can kind of see it there which shadow of
mordor that's how like their their canopy and their leaves were it's all kind of merge together you
have the

branches and leaves together but like the thing I learned on Far Cry was that on shadow of war you
just decoupled so you can have that you can have your branch and your leaf separate so that kind of
comes with a bunch of benefits like some of the key ones is that like it gives you much more texture

resolution for your leaves so like you can imagine that like I had the house small they are there
and how big it is there and then also by proxy you kind of get a nicer 3d look which all kind of
outline how we get there and just keeps things flexible no they kit like I said and I started doing
this with trees

initially and then after that kind of like migrated to bushes and then Ivy and it's kind of like an
overall modular approach and philosophy to to everything I was doing this was basically monoliths
first stab at making an open world so they kept things pretty simple like the grass is pretty basic
they're just like

kind of one type maybe some some bushes and peppered through there they only have like really one
tree type that they just kind of rotated and scaled throughout it had like a unique bake bar yeah
things are all really stylized as well too like the grass was really thick there were huge so they
want to improve

on a lot of that and then this is what you end up with on shine of war and look kind of like a
similar kind of lush map tried to push a lot more like the tree variety and shapes and sizes try to
push for a lot more of the variety and in the grass in terms of the composition of what's there

and just kind of pushing stuff to took a more kind of realistic sizing in terms like the thickness
of stuff and this was like our dentists map vegetation wise oh wait

another part of that there was this dense forest okay it was alone for a lot of the production
constantly on top of it there's like also the gameplay rap of like if you're on a mount like this or
if you're running to be able to run over all the fruits that are sounds a big-ass from art direction
so yeah and kind of

still for my portfolio like kind of looking at that intro image again you can kind of see how like
the leaves have kind of MOT you can see the lining and like the shape break up so it's like kind of
like the benefits of having that modular approach can see it on the IV here and that same map and
this volcanic

region of the of the world and this cave region there's a lot of variety in the maps the city map
and that's the snow one from the vertical slice that and they're like redoing the trees and
polishing up the ground foliage that they made so yeah I'll talk about the modern approach but I'm
also just gonna

talk about the overall process and like the process usually starts as with anything in environment
art with reference so like starting off like it's good to get really detailed shots of your leaves
your bark the overall silhouette of the tree and then also just how it's being distributed in the

world right and grows and for the first hot tip like one thing I found on this project was that it's
good to start with a scientific name for when you're googling for example that live oak tree out
there on the left like don't search for live oak trees search for it's like latin name which is
quark is Virginia no

that way you'll get like much more higher higher res roof if you're lucky like you might get like
Liberty leaf scans that some botanists already done and you could like just reference that for your
texture for that hanging moss from like the dense forest you saw I started looking for hanging moss
look

for Spanish moss or you want to go crazier that I don't even want to try to save the Latin name for
that and then you kind of take all that like look for variants of the same thing especially for
trees so like focus on large making small dead maybe and then organize this one like Photoshop and
purif into like a

style sheet this is kinda just like a slice of one where this was a eucalyptus tree using that lush
map and kind of used it pretty close i reference it pretty closely that was like the first pass that
i did and then just kind of an overview of like what a style sheet would look like don't try to read
like

small text but like this was kind of like two regions of the same map that are broken down like
you'd like you find your trees your bushes your grass like overall shots close shots so then you
just reference that along your production of your of your vegetation and then so step two of the
trunk

texture I ended up using like a photoshop endo and ZBrush workflow for this which was inspired by
Steven Oberman overhead sucker punch with some tweaks you had like this like really nice energy
breaking all them that the process and I ended up like not using a substance workflow for this just
because

as I said I kind of joined mid production so I didn't really have time to like ramped up on
substance and like kind of learned that properly to in into three months to like be really fast at
it so I kind of stuck to what I knew and like made that really fast so first step is just getting
bar graph this was like

a calibrated texture that I lead had taken or you can just take something online make it tile it's
like it doesn't have to be PBR friendly at this point like you can see there's a large dark spots
there that are totally out of range and then from there you take that generate a really rough and
dirty height

map like this is not pretty honestly it's like well it's almost embarrassing the show but like
that's the height map you get and then you take a plain displace that in in a 3d package and then
you use that as a guide for sculpting really so you bring it to the sculpting stage and then that
you clean

it up and you know you pull out the shapes and focus on like a lot of the large and medium details
you'll have to worry about the small details cuz you can kind of do that in Photoshop so there's a
big difference between what you started there and what you end up with the sculpt after and then
like I

said micro details you just focus on doing that really quick and endo then this is where you
finalize clean up the diffuse and all that so yeah the big difference between this and what you
started would and to be PBR friendly and all that so that was kind of the end result kind of like an
internal marmoset

render I'm in the pros of this is that the there's a really quick turnaround for this so like I was
able to pump out like near-final bark in like half a day a day depending on the complexity you have
really clean height map and normals for blending or tessellation we end up even being able to use
the tessellation

for the PC version of the game which was great so yeah the marmoset thing is not all and for cons
personally I kind of like using a two-to-one ratio for a chunk textures just because like it
requires less tiling because of how vertical trees are so that way like you can

imagine that like there's like tiling sculpt issues in ZBrush because like it's not it's non square
there is some tile and cleanup to do but that's why I come I kind of stressed I like doing the
stylesheet in the beginning because you can kind of get site off from your lead artist your art

director and then you're not gonna be like wishy-washy in terms of like what you're doing and where
there's room for improvement obviously like this workflow would map really well to substance
designer or painter just taking your height map and and using that in designer or your bacon and
painter and

then for photogrametry you can obviously do that as well if you want to push like a really realistic
stuff I'm just having your 0r1 bark at the bottom and then having a tile - like a tiled version of
that same bark up top and like speech create actually has like a lot of features to to help support
that and

then for a hot tip it's kind of random one and after something we've been using a lot on Star Wars
lately just for like displacing low-poly G or I'm mid poly G or rather you just use your height map
would so like in here those roots that you see in the middle there that's not part of the tree
that's kind of just

like a rootkit that's that we can kind of place for gameplay so we can jump over it and stuff but
honestly that was just like a simple spline that was displaced with the height map and it's like
super quick super easy you can pump out things really quick I mean that's what results of it there
was like pretty

much between all these seven parts plus the other one you saw that covered like all seven sorry all
five open worlds so I just reused a lot and try to use all those smartly and then for the leaves so
this is where I kind of like the modular approach really comes together where again here kind of
trying to work

keeping production in mind and like you don't have to do like a million leaves you just can't kind
of just do one really nice one and use that and recolor it and things like that so here the leaf is
high poly and again here it's like it's not crazy pretty nothing it's like and the outline isn't

even there you're just making like simple cuts and again you're just focusing on large details
medium details not worrying about the small ones because that can come later your outline you can do
that in Photoshop you don't have to spend time like cutting all that out in your model so I'm just
always

trying to keep production and efficiency in mind um and then you bring it all together here

so yeah I opted to use Petri in terms of like baking down the texture sheets just because like 3d
packages aren't always the greatest with like alphas unless you're using v-ray or whatnot so you're
just basically taking that same leaf that you created your branch texture you're creating your
branches you're

composing your leaves like that and then you just make it out it makes like really clean alphas and
clean normal Maps for that so yeah it just makes it really quick and that's why you kind of do your
branch at first cuz like you can just easily pump this out after four hot set number one you
probably notice if

you ever done vegetation that the first first time you put it in if you don't have any any custom it
Maps like you'll just kind of get that weird deterring as you kind of pull away from trees so that's
due to omit mapping so like there's two ways of fixing that you can either go into your cut your
your your

custom map map go into the later ones and like with a one pixel brush just like fill those in or you
can level it out one thing I found as well is that if you're using like the DDS format you can
actually just turn off nib sharpening and you can kind of get away with it so for like things like
pine needles which

are like kind of sub pixel big like definitely useful cuz that way like yeah it'll hold up well at a
distance you're not gonna get any of that deterring and weird pixelization and then another one is
creating blurred edges it's super important something I kind of just took for granted and just did
without

thinking about when I was on Far Cry but it really kind of came together for shadow war when I when
I was doing it cuz I was working out like some grass and then like I just did like a background
color that was kind of roughly matching it but that doesn't work great because as you're mapping out

that color will bleed into your in your actual color of your leaves or your grass or whatnot so it
doesn't stay true to like what's on your texture map so this is one way of doing it and actually use
the script that I'll be sharing at the end oh so yeah from there you just take that texture sheet
that you had and

you're basically just individually modeling and L OD'ing it so you can kind of see there it's like
pretty simple models you try to keep the dead pixels to a minimum and like keep it really low geo
and then as you can imagine this is why you optimize and really in the end you're not optimizing
your whole tree

you're just optimizing the individual elements from there you bring all of that into SpeedTree and
you form like a kind of cluster like this so this kind of like the big difference between like the
standard workflow and this modular approach where I like typically this

would have been like one big card kind of just cut up and like subdivided but here you're kind of
like keeping a tighter and keeping it tight around all the Alpha so it's a bit more optimal and
gives a nice 3d look overall and then this is your export tree so you basically bring your clusters
in here

and you basically make one or two variants of them and then you're just instancing across your tree
so like you're you're not like placing all these leaves like super uniquely it's using that same
base cluster and you're just spawning them on your on your trunk and branches so for the pros on
this

obviously you have like really good texture resolution you can kind of see it there just kind of you
could you get two to three sometimes four times more resolution depending on what you do you got a
nice 3d look from those clusters and as a bonus to you it reduces overdraw so like I kind of did a
quick

example for the team at the time where you just have like the standard cards and versus like the
clusters and spread spreads things out more things are cut title more tightly around it so it's a
bit more optimal that way one of the cons though is that it does generate more try count using this
method like

for example so kind of these two examples here the the top one is like kind of like the lucious map
that we had in the game those actually have to be like some of the most optimal trees those were
between seven and ten thousand tries but because it was so there was so much more density but then

those bottom ones and there being some of the most expensive ones because it was a city map and
there was more sparse so that was like 17 K which is like a lot many tree but so that's where
there's room for improvement obviously for your later LEDs you can kind of bake it down to a more
simple card and keep

room in your texture sheet for that that you just led down to if you want to and speech we has a lot
of like simplify functions that make that really easy and then also if you want to push this even
further which is why Ubisoft did they built like their whole vegetation system around the cluster
instancing and that

they cover all this and judi see talk that i linked at the end but they basically just take those
clusters and like that's what you're the cost for memory wise and rendering wise and they're
actually using the same notes and SpeedTree to instance them across the tree in game and then in

terms of imposters um for shadow four we just use Petrie's compiler ones which were okay they were
like you have to do a lot of hand tuning at the end to like make them look decent and work with your
trees so they're definitely benefit of having like a one button solution in your engine which can
kind just generate

which far Christ's engine did have and talk about the GDC talk as well it's not something I had time
to push on on monoliths engine and ran a lot tip just like really quick optimization one it's good
to just have your geo resolution go down as you go up in your tree just because the player is down
on the ground

you have the roots and the bottom so like up the top you just really have like four sided cylinder
is super simple so easy optimizing trick there and yeah that's kind of the results this was written
like the lucious map from like that's been that spiny forest the general open world that city map
again

and those trees that was like two parts of the same map and a volcanic area to the snowy area and
yeah so I'm moving on to bushes so I wanted to use a new creation method for them because there were
yeah there's a bunch of issues with the previous games bushes so I wanted to like leverage the
modular approach

obviously to like make a whole bunch of variants for all five open worlds because they all have to
be like relatively unique I want to improve on the quality to make them look fuller visually and
then also they end up being like really expensive in the last game so they want to optimize that and
then

also just leverage like the new instancing tech that we had in in the monolith engine so yeah and
then also there's like a new dinner in fact that they wanted to leverage as well and also we had
like fire propagation the game that got added for gameplay so we needs to make sure that anything
that got

burnt look good and didn't look like it you could hide in them so a bit of a before and after
comparison

so that's what the bushes in the last game the movement is like a bit stylized really poppy when you
move then the camera would crush the leaves you lose you the player it's a lottery issues like I
don't want to like get away from and they just kind of built their bushes like this dome essentially
and it was

empty inside and there was like all the leaves around it so I was like I just kind of a bit of a
weird way to build it but it worked at the time and this is what we ended up with on shadow of war
so the bushes are overall much fuller when you're moving through them it feels a bit more natural
then when you pull

the camera and just dinners so you can kind of still see the player and not impede on gameplay so
yeah overall it's pretty happy with it and then again here it's like leveraging the modular approach
the leaves and the branches are separate I'm not gonna go through all the steps again but I
basically is

created like a reusable layout of leaves that I use across all five open worlds so like the top left
one that was like used across like two even three Maps almost where just like that snowy version
wasn't that's no snow map that's second one just with some tweaks to make those colors look more
muted and more

aggressive and then also more ashy because it's the volcanic area did that and then after for the
bottom one that's like the lush area so things are more vibrant more saturated added some flowers in
there for good measure so it's like it's just like little tweaks but that make them feel a bit
better per

map and then also you can kind of see there too like for more variety it's good to have the full
lifecycle of the leaves on your texture sheet just from like green to like mm mid-range and dead I
just for more variety when you're building your cluster in the next step here because you can kind
of have

different ratios of them so again same process here you're taking that texture sheet you're cutting
it up you're a loading it and then you're assembling it into this cluster here and it's like fairly
cheap like something like 700 tries and honestly that was the bush essentially just that cluster so
you're

basically taking that and then we had like 2 2 prefabs like a large and small bush and then I was
just instancing that like 20 30 times and then just leveraging the instancing tech that we had so
like draw calls were not a problem here and I just kept it to that one cluster so it kind of made
those

bushes and it was as simple as that really so yeah in terms of poly count like the previous bushes
or something like 15 20 K and there's this roughly matched that not that it really mattered because
of the instancing tech but yeah they looked much fuller even though they had the

same same res so honestly this was like kind of one of my biggest wins on the project in terms of
like creating them really fast in it so where'd the modular approach I kind of really came useful so
like I just create like a fast variance the bushes for all five open worlds and as a nice surprise
to like the GPU

performance ended up being 50% cheaper when I was profiling this fun console just because it was
laughing just that new tech and it worked out really great and then just because of how it's built
as clusters things look more natural when burned and also when you're moving through it so that's
good

in terms of shadow performance that was the one con it got expensive so as an optimization I had to
like turn off shadows for later LEDs and just keep it on for LOD zero so that's where there's room
for improvement obviously you can kind of simplify later LEDs or just make your clusters half as
cheap and then you

could probably keep shadows across the whole range and then here literally a hot tip if you have
fire propagation in your game it's great to use gradients for your alpha until I kind of define
where the burn direction will happen so kind of keep like your white core and that's where like
it'll burn down to and

then you can use photoshop special filter to actually just test that I would burn on here's a quick
example [Music] so they wanted like Burton books just to not look like you could spell through them
because all the bushes are used for for stealth and cover so what kind of

see it for this like one patch here on the left he's gonna kind of burn down really quick like blink
and you'll miss it but that's just using the gradients and then that way when you're walking through
it it's not gonna feel like you're getting cover in it well you can't cover in it

so yeah that's kind of like examples of bushes from the portfolio and like the dense forest in that
cavernous area which is like just the exit of one in that volcanic area I was mentioning and yeah
now for grandpa Legion ending with this and honestly here there's no modular approach really a
pretty

standard Atlas creation here just because like Graham voyage is like Mass propagated way more than
like trees and bushes so it doesn't really make sense to push as much poly count here because I
think though just like probably tank performance on most engines and here a hot tip that we kind of
like realized

mid production was that without a new instancing effect there was like kind of like an upper limit
of like how many types of vegetation you could have so I think that's something like 30 but then
like your texture sheet would actually contribute to that vegetation type limit so like for the
first Maps I built I

split the vegetation per region where like this one Wilder area we've had one sheet in the city map
had one sheet but that turned out to be like kind of like a ways cuz you're wasting a type on that
so that helps you performance might be the case for other engine I'm not sure and yeah so for the
ground fold is

pretty simple I tried to map most elements to a single triangle as you'll kind of see in the video
and that way you can kinda just have more density when you come to map it to a single triangle just
cuz imagine if you're using a quad you have like double to thing and it's like more that twice

twice is expensive so here yeah just 25 tries you can like LED it down just from by um by removing
the single triangles and in terms of like diameter we kept it to like one meter roughly just because
like if you're like walking on in crushing it like any bigger than like 2-3 meters it kind of

looks goofy so that was kind of the happy medium we found and another thing that I kind of took for
granted on on the far cry engine was normals cuz like the engine racks are just do it for her for us
I realized cuz when I threw in grass for the first time on the monolith engine the self AO was
really bad and

really ugly Mel's like what the hell and they're all looking at it with the programmers and yeah
they're just like have you checked your match more moles like oh no so yeah you start to like point
them up like not fully up or else they're not gonna get any shading but just like kind of like this
so just

something to keep in mind if your engine doesn't do it and then hot number one for this it's good
this taper the scale of your grass as you get to the edges you can kind of see it there roughly
we're kind of makes like a bit of a triangle so that way that's for like when you have like your
grass

coming up on like the edge of a path or whatnot where it's terminating like you'll kind of get a
nice gradient it's not gonna be just be like a wall of grass so it blends nicer and then in the
spirit of blending again for number two if you're blending like a green and yellow grass it's good
to like have a

bit of each and the texture and the model so like if you have a green grass have a bit of yellow in
there and they'll blend better when you're mixing both together and so for propagation we end up
using a mass propagation system for the on the height map terrain essentially so the tech artist
would do

like an initial path and world machine to propagate everything and then I'd kind of go in and like
campaign a lot and just like sculpted terrain so it spawns better and like because the maps were big
but like not that big that you couldn't do that so that was like ok to do and then from there I'd
kind of take

that that painted layer of grass which I was just painting like the terrain texture and I bring that
in substance designer II that's where it kind of used it slightly here just super basic functions
where I was just using noise masks to break up the spawning and just kind of make things feel more
natural

we're on a Oh so it doesn't spawn inside tree trunks and things like that and then for trees and
gameplay bushes those are all hand place just because design levels I needed to like control over
that so initially they would do a pass on placement and then after I'd go be behind them and clean
it up so you know

uh for room for improvement obviously if you're making like a bigger open-world you could definitely
leverage who do you need to like get you like 80% of the way there and then you can just focus on
the last 20% so for the last step tuning if you happen to have like a dedicated texture artist on
your team it's we

found that it's great to have them do a first pass on your underlying terrain texture that you'd
spawn your grass on so here you can kind of see an example from like Josh Lynch's portfolio who I
worked with so this was like particularly successful I'm the one map that we worked on together so
he kind of

like did a first pass on his texture through it in the engine I saw that and I was like okay I'm
gonna build my cards on top of that and then I just used the same kind of call and values that he
had in his texture and that had like bushes and plants and stuff like that on top of that so I did

that through it in he saw that and he was like okay cool yeah it's like those same color notes and
stuff in his texture so like that way it kind of just like blends together really nicely and
harmoniously so that's a good way to work with your texture artists if you have if you have one so

where there's room for improvement there there's it's definitely beneficial to like yeah combine
your texture artists for your vegetation artists but potentially another environment artists like
rocks or whatever that way you can have like the same moss that's being used for the terrain for the
for the

tree bark and for the rocks so it's all consistent then like across biomes so that's that's kind of
examples from like that map I worked on with Josh things blend really well between the grass and the
Train kind of like not a big difference between the bottom and the top so that was like really

successful only we did we pumped it out like really quick - it's one of the last pops we worked on
so yeah and then just kind of like asset breakdowns from the different Maps

so yeah yeah it's kind of like the stats it was kind of funny compiling all of this yeah and
confirmed terms are like all the unique foliage I created that's like pretty much it for each map
tractor uses reused as much as possible but yeah ended up kind of pumping out all of this

and like the twelve months just kind of crazy luck back on in terms of key takeaways kind of looking
back on all this these are kind of the four I can think of when I was like looking back on in my
time so number one reused is your friend one to be proactive when you're working on vegetation three
work in

passes it's kind of a given but always good to say and then number four the speech relook is totally
avoidable and I'll break each of these down so reuse is your friend honestly I couldn't have like
done all this vegetation if I wasn't kind of using this modular mindset and approach for things
because

I kind of thought thought about it like yeah just starting with the trees which translated to the
bushes to the ivy kind of thought about it from like macro to micro really like I was reusing trees
and bushes across maps reusing the bark across multiple trees and multiple variants and then we're
using that same

cluster along the same tree and across different grants as well so you just kind of take that
mindset and you like to push it to the extreme in that sense because like yeah in this case it would
have been wouldn't have been like particularly efficient to like sculpt every bark uniquely like or
just like

every tree like the whole the whole trunk so just thinking so Sowell textures and reusing as much as
possible and I hear a quick example of like the pine trees I just made the first the top one first
for another map and then have to make the snowy version for the snow map so didn't have to reinvent
the wheel

through snow on there maybe leaves a bit more heavy and call it done so number two be proactive so
given that you're like a smaller team typically one person or even just a couple of people your
small team but your your work has a huge effect on the game in terms of GPU and CPU performance so
it's super important

I kind of keep on top of it um this is kind of like an excel sheet that I had kind of had going for
the whole project for like just the cost of vegetation as I as I I was working on it so I'd kind of
often do like pre optimization passes post optimization passes just to see how much I got back and
yeah that's super

important cuz like have like one story that I can think of where one day I just came in to work and
then suddenly all the vegetation was like twice as expensive and I was like what the hell look at
the Fling happened and then then I was chasing it down with a programmer then turns out like some
other unrelated

change in the engine like cause that but like had I not had my my stats and data to back that up
like we would have been with sitting with that not sure what to do so that was a good catch so yeah
we're closely with tech art and programmers on that end for debugging keeping your rendering
features for veg

like up-to-date and all that and in that same vein as well for the hot tip it's good to like not
have one master material for all your vegetation just because it's good to separate it by shader
type for like leaves trunks grass bushes because that way when you're profiling on console

it's typically broken down by shaders so you can kind of see exactly where your cost is coming from
so three working passes so this is pretty much a given for most environment artwork but it's kind of
a pretty important vegetation just as you're building up the rest of the world to kind of go along
with it so

like in specially in speed tree as well so your first pass you're just working on your initial pass
of your models and textures and you're keeping things pretty loose in speed tree at that point
keeping things procedural still just cuz you want to create variants like really quick so you can
kinda see the example

there for like that same eucalyptus tree that's still using the default speed tree textures and
stuff but it's in your second pass that's where you're you you swap out everything essentially your
own textures your models your own bark so and that's where your hand tuna lot as well so and that's
where you're refining

each of the variants we're worrying about your unique silhouettes on as you turn the tree the over
draw all that tweaking curves on the tree I mean that's like the second pass there which actually I
was like really unhappy with and that's kind of like a reason to that to work in passes because like
maybe you

pumped out work that you weren't happy with and you have a chance to go back to it and like apply
what you've learned for later trees or vegetation laughter and this was a good case of that so there
was a big pretty big difference between the second and third pass here and then for the third pass

it's this my more minor things more performance refinements more micro detail polish so like a lot
of the profiling kind of feeds into this and then also you just make your normals pop more with
lighting and as that's getting finalized picks up your sss and things like that and yeah and number
four the

speech we look is totally avoidable so like i think SpeedTree and like world machine typically kind
of gets flack for like oh that's a world machine mountain and that's speech we tree and like sure if
you stick to like defaults that's what's gonna get what's gonna give you but like the power comes
from like that

you can customize everything and like really push things so like at the end at the end of a tree
this life cycle and again i guess like you hand tune a lot by the end so it's like those those curvy
trees those that was larry all in SpeedTree i didn't even end up using like a custom model for the
bark it was

just just kind of curves that i curved up in the tree and use branches and creative ways to like
just bend them down things like that and then also there's like lots of benefits for LEDs and
optimization for his bee tree down the line and that'll save your life a lot when you have to like
optimizer pro

if you're profiling every programmer tells you is like you need to cut down the veg cost by a lot so
you can do that really fast so again just keep things procedural to in the beginning generate your
variants and then gradually whittled down from there kind of same symp run principle

has an environment art from big to small so yeah we're in the end finally and yeah that's kind of
like the swath of work when i had the light left mullet sent that out so like yeah really proud to
have like cuff pumped out that volume of work in that short amount of time - kind of like a
dedicated team that i

would have had like at a bigger street here and whatnot so like honestly like I'm not kidding myself
like the work I did wasn't like groundbreaking or like change the bar visually or anything but like
I take pride in the fact that I executed on it competently and made the best of like just being
alone

so yeah and as you can imagine like that was like two projects in a row working on vegetation so
like how you're looking for new challenges at that point and like want to get out of that niche so
that's what brought me to respawn I'm kind of done gestation so you know and they're like cool
babies and I just been

doing a lot of hard surface work actually for the last few years out of barely touch vegetation

[Music] trust no one yeah we've done a lot of this ship that's gonna be shown here massive star
destroyer galaxies changed

[Music] whatever you do know reach within

[Music]

66

[Music]

trust only in the force

a pretty big departure from vegetation for the last two years so just quick note about Mollet
they're hiring if you're interested in them we're hiring a bunch on respond to across all three of
our projects on an apex legend Star Wars and our super secret VR project so check it out if you're
interested in terms of

links there's a yeah my slides will be up there and that link I have like the Photoshop dilation
script I mentioned that GDC talk from far cry that Bart workflow that I mentioned from Steven over
men and also just a random like Riv groped script I use so yeah and questions if I don't answer your

question here feels pretty head me up pretty much everyone's under social media so that's it oh
thank you very much [Music] [Applause] [Music] any questions come to the stage please

can have been that clear I was probably speaking too fast yeah hi you have been working with day and
night scenes or maybe I should say low and high light yeah and do you have any tips or dars are
there some changes to the process if you are working with the low light scenes for the the foliage

honestly not really cuz like ever since the switch to kind of PBR like that's kind of the whole
point of it so like as long as you keep your diffusers calibrated and like in range it should work
in both daytime at nighttime so I was always kind of just checking against that so as long as I was
fine it should

be good okay yeah hi thank you for the talk I've got a question you briefly talked about the mass
that you created for spawning the vegetation yeah could you elaborate or talk briefly about the
rules behind it because we've vegetation there are some well if you look at the

nature there are circles about the trees and what will be could you elaborate a bit yeah honestly um
so like our mass propagation system like you could kind of define like a spawn range for something
so like you could kind of have like a radius that something spawns in so you it's multiple radiuses
of like

different bushes and stuff like that so you kind of like defined it like that it wasn't particularly
like like crazy precise in terms like nature that kind of went by I a lot but yeah we just defined
it by that basically like a spawn radius and then after it would just base it based on that mask
yeah

questions are there even though thank you very much once again Joe being carmaker you [Music]
[Applause]

