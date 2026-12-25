Round 2. I verified your findings: the feedback at 0xd16678 (I had found it too, after sending the brief), the f84b70 step, and your one-byte change (0xd16656 BA->8E). I ran the game's own function 0xd16480 natively with simulated frame times (clock.c, results in clock_native.txt): average speed 100 %, the stall above 115.4 FPS is gone, catch-up after "long 118 then 90 FPS" falls from 121 % to 101.5 %. Agreed: GO for that byte.

But it does not fix what the player sees under VRR: the per-picture game time still jumps. RMS error of single pictures: 48 FPS 6.7 %, 65 FPS 9 %, 85 FPS 10 %, 100 FPS 13.6 %, 70-110 random 14.4 %, with single pictures from 78 to 153 %. This is judder in camera and animation although VRR shows each picture on time.

My proposal (please attack it): make time continuous and keep the solver counts integer.
 1. Clock: skip the floor (your d1664a C5FA -> EB1C), so +39c and +19c hold the smoothed continuous dt; feedback stays.
 2. Havok step at f84b70: keep N = floor(dt*360+0.1 or +0.5), at least 2, and A/B as solver subdivision counts, but give each advance a DURATION of dt*A/N and dt*B/N instead of A/360 and B/360. So physics time equals gameplay time exactly, and the solver subdivision length varies only slightly around 1/360 s.
Disassembly: havok.txt.

Questions:
 a. Is this possible with few bytes? Where exactly are the durations computed (f84ca0 and the second advance), what do 0x61be0 and its callers need (count, reciprocal, duration, duration/count), and does anything else assume duration == count/360? Give exact bytes, with free space for a longer sequence if needed (name the cave and prove that it is unused), or replace the constant load 1/360 by a computed value.
 b. Does variable subdivision length harm Havok here (solver tau/damping, motors, constraint warm start, contact caching)? The outer steps already vary between 2 and 9 ticks. Is my variant better or worse than today's 2+1 / 2+2 changes?
 c. Who else reads +39c or divides time into 360ths or 30 Hz ticks?
 d. Is the smoothing filter (0.8333/0.7347/0.0245) a source of error once the floor is gone? Does the snap to 1/30 cause a jump around 28.6-31.6 FPS?
 e. Verdict: one byte only, or one byte first and my variant as a second test entry? Name the biggest risk.
Separate PROVEN and GUESS. Under 900 words.
