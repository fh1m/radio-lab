![Radio lab: the spectrum of an FM station, with one sharp spike standing alone](docs/img/banner.png)

# Radio lab

There's a cheap dongle for watching television on a laptop. Some years ago people worked out that you can ask it to skip the television, and just hand you the radio waves as numbers.

So in September 2026 I plugged one in, in Dhaka, tried a few places on the dial, and saved what came out. There were 146 million numbers, and they look like this:

```
127 128 126 128 129 127 127 125 128 128 126 129 ...
```

Then I forgot about them. In December I set a coding agent on them, to see whether there was anything in there.

## There was a radio station

![The spectrum: sound on the left, a sharp spike at 19 thousand, and a mirrored pair of bumps round 38 thousand](docs/img/station.png)

That's 100.0 MHz, for nineteen seconds.

- **On the left**, up to 15, is the sound. It's what comes out of the speaker.
- **On the right**, round 38, is the *difference* between your left ear and your right. An old radio with one speaker never notices it's there.
- **In the middle, all by itself, is a plain tone at 19,000 hertz.** It isn't music. It's the station saying *I'm in stereo, and here's the beat to unpack it with*.

Stereo FM stations send that tone all day long. It's too high for most of us to hear, and your radio filters it out in case you can. It's been there the whole time.

## And it can check a clock

Here's the bit I like. That tone's meant to be *exactly* 19,000, and the station has an expensive clock to make sure of it.

My dongle has a cheap clock. If it runs fast or slow, everything it hears comes out slightly flat or sharp. So I can use the station to check it:

```
$ python3 pilot.py september.i8 --rate 2048000
There's a station. Its tone stands 22 dB out of the hiss for 19 s.
It should be at 19,000.000 Hz and I measure 19,000.026.
If the station's perfect, this dongle's clock is 1.4 parts in a million slow.
```

That's a watch losing about four seconds a month. A second recording, made separately, says 1.8. **That's a clock, measured to a couple of parts in a million with somebody else's music.**

Then there's the station at 88.0, which says I'm 27 parts in a million *fast*. Same dongle, same day. They can't both be right, so at least one of the stations is a fraction of a hertz out. The rules let them be out by two, so nobody's in trouble.

> One clock tells you the time. Two clocks tell you how much to believe them.

## Try it

You don't need a dongle or an aerial. There's a station here that doesn't exist:

```bash
pip install -r requirements.txt
python3 pretend_station.py out.i8 --ppm 25     # its clock's 25 parts in a million fast. Don't tell the next line
python3 pilot.py out.i8
```

If you've got an RTL-SDR, record with `rtl_sdr -f 100000000 -s 1024000 -n 6144000 mine.i8`, using a station near you. There's also a live analyser for the terminal: `python3 -m analyzer --live`.

## Being honest

- **Who did what.** The recordings and the live analyser are mine, from September 2026. `pilot.py`, the pretend station and the sums were a coding agent (Claude), in December.
- **"If the station's perfect" is doing some work in that sentence.** I'm trusting that the one at 100.0 is. I haven't got a better clock to check it with.
- **I recorded far too quietly.** In that nineteen seconds the numbers only go from 114 to 141, out of a possible 0 to 255. It's like photographing somebody across a field and then zooming in. It still worked, which says more about FM than about me.
- **Another recording at 100.0 has no station in it at all.** Same place on the dial. I didn't write down what I'd changed, so I'll never know.
- **I changed the live analyser in December** so it finds the dongle in any port, and I haven't had a dongle plugged in since.
- **It only listens.** This dongle can't send anything. The recordings aren't here, because the programmes aren't mine. Check what the rules are where you live.

## Licence

[MIT](LICENSE). By [Fahim Faisal](https://fh1m.me), Dhaka. The dongle trick is the [Osmocom](https://osmocom.org/projects/rtl-sdr) project's.
