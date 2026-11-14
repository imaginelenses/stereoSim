I'll start with the accuracy and localization-blur numbers, then work through the other questions.

Search results give the MAA headline numbers. I'll open the full text of the reverberation/position MAA paper to get the 0° vs 60° values.

I read that one in full. Next: absolute localization error with non-individualized binaural rendering over headphones.

Opening the bioRxiv full text (Oberem et al.) to get actual azimuth error numbers, including lateral vs front.

The MIT Press open-access chapter of Blauert's book appeared in results. I'll try to read it directly for the localization blur values.

Blocked. I'll try to find another source that reproduces Blauert's azimuth table.

Blauert's exact table isn't reachable, so I'll flag that as unverified. The PMC4769260 paper looks directly relevant to ITD/ILD interaction with noise; opening it.

PMC blocked the fetch. I'll search for this paper by topic to get its content through search results.

The Klingel & Laback arXiv paper on ITD/ILD reweighting via lateralization is highly relevant to personalization from listening tasks alone. Reading it in full.

That paper gave several verified numbers (lateralization RMSE, response variability, cue weights, reweighting speed). Now for Q3: methods that personalize ITD from listening tasks alone.

The EURASIP open-access article describes a subjective ITD scaling test. Fetching the full text.

The Colburn et al. review gives JND values and may discuss dependence on reference position. Fetching to verify.

That paper is the closest match to the user's renderer (spherical head model r = 87 mm, ITD plus shelving ILD, no pinna), and I read it in full. Now Q5: externalization and reverberation.

Begault et al. (2001) is the key paper on reverberation, head tracking, and externalization. I'll try to read its full text.

ResearchGate refused. NASA hosts many of Begault's papers, so I'll search for that copy.

I have Begault's abstract-level findings only. Let me get the Hartmann & Wittenberg (1996) externalization result, which is specifically about ITD/ILD-only synthesis.

Hartmann & Wittenberg's abstract is verified, and the Best et al. 2020 review summarizes it. Now Q2 needs direct evidence on reference-matching vs absolute pointing precision.

The bright-spot paper is a major find for this stimulus choice. One more search for the Q3 names the user listed (Schönstein & Katz, Spagnol) so I can say plainly what they actually do.

Blocked. I'll search for the paper's details through other indexes.

Research is done. Before I write it up, I'll check the project notes for the panner so the plan you just described is filed.

I read the full text of seven sources; the rest are abstract or snippet level and marked **[U]**. Google Scholar, ResearchGate, AES, the MIT Press Blauert chapter and some PMC pages blocked or returned abstracts only. I never obtained Blauert's localization-blur table, so none of its numbers appear below.

**Verified [V], full text read:**
- Dietze et al. 2024
- Rummukainen et al. 2018
- Klingel et al. 2020
- Macaulay et al. 2010
- Colburn et al. 2006
- Gutierrez-Parera et al. 2022
- Oberem et al. 2020

## 1. Accuracy and minimum audible angle (MAA)

- **[V] Absolute error for rendering like yours.**
  - Klingel et al. used 2–4 kHz noise with ITD and ILD only (no HRTF), and listeners pointed with the head. Pretest RMSE was 13.0° (SD 4.9). Response scatter (SD of residuals) was 10.6° before training and 6.5° after a 7-day lateralization training.
  - Your ±8–15° scatter is in line with the literature.
  - The paper notes these stimuli were probably not externalized.
- **[U] Absolute error by azimuth.** I found no source with errors at 0°, ±30° and ±60° for ITD/ILD-only headphone rendering.
  - Secondhand, free-field errors in Makous & Middlebrooks were mostly under 5° in front.
  - A review citing Blauert gives localization blur of about 5° in front, rising to about 20° laterally.
  - Oberem et al. (HRTF-based) is not transferable. Its azimuth errors were dominated by front-back confusions: 36.8° front, 16.9° side.
- **[V] MAA near the front on headphones.**
  - Rummukainen et al. used a spherical head model (r = 87 mm), ITD plus shelving ILD and no pinna model, with pink noise. They found a 1.30° MAA at 79.4% correct, with a ±10° roving offset.
  - This is the closest match to your renderer.
- **[V] MAA by azimuth and reverberation.**
  - Dietze et al. used noise bursts in a simulated room. The anechoic mean MAA was 2.36° at 0° and 5.77° at 60°. With reverberation it was 3.78° and 9.09°.
  - The authors say thresholds grow toward the side because ITD/ILD change more slowly with azimuth there.
- **[V] Mills (1958) tone data, read via Macaulay et al.**
  - At 0° the low-frequency MAA matched the ITD JND; at 1500 Hz it was about 3°.
  - At a 30° reference, the MAA between 1500 and 4000 Hz was about 6°.
  - At 60–75° above 1500 Hz it was indeterminately large.
- **Gap:** I found no MAA for noise at ±30° or ±50° over headphones.

## 2. Reference-based tasks

- **[V as a claim] Relative is more precise than absolute.**
  - Carlile & Leung (2016) state that the MAA is at least fivefold smaller than the precision of absolute localization. They attribute this to the task: a judgment against an anchor versus a single-interval absolute judgment.
  - Dietze et al. repeat the claim. I did not read Carlile & Leung's underlying data.
- **[V] Discrimination was less noisy than identification.**
  - In Macaulay et al., listeners were much more certain about left/right order than about absolute locations, and found discrimination easier.
  - Identification scatter grows with azimuth and angular span.
- **Gap:** I found no study that compares slider matching to a reference against absolute slider placement. Everything above is left/right discrimination.
- **[U] Closest prior art.** Härmä et al. 2012 proposed picking HRTFs through a relative placement task. The abstract says the results were mixed and inconclusive. I could not read the paper.
- **[V] Procedures used.**
  - Dietze: 2AFC "left or right of the first", 1-up-2-down, start at 20°. Steps were 5°, then 2°, then 1°; 15 reversals; threshold from the last 8 reversals; 18 familiarization runs; no feedback; ±30° jitter on the start position.
  - Rummukainen: 3-down-1-up, steps of 1°, 0.5° and 0.1°, up to 120 trials per track, 15 reversals.
- **Inference, not sourced:** from Dietze's side MAAs (about 6–9° at 60°), a 6° offset at ±50° sits near threshold and 15° is comfortably above.

## 3. Personalizing without measuring the head

- **[V] Self-adjusting ITD is hard.**
  - Gutierrez-Parera et al. say letting listeners self-adjust to their perceptual optimum is difficult and time-consuming.
  - They instead regress an ITD scale factor on two measurements: intertragus distance and head perimeter.
  - They tested ITD scalings of ±15% on dummy heads. For 7 of 21 subjects (B&K) and 10 of 21 (Neumann), the perceptual optimum sat at the tested bounds or the fit was unusable, so those subjects were dropped. Some answered erratically even with their own BRIR.
- **[U] Lindau, Estrella & Weinzierl 2010.** Listeners adjust an ITD scale factor in real time with head tracking, against a real loudspeaker reference. It needs BRIRs, a tracker and a real source, so it does not map to a static slider.
- **[U] Measurement-based methods.**
  - Algazi 2001 (head radius from head width, height and depth) and Bomhardt 2016 (ellipsoidal ITD) appear only as references in papers I read.
  - Duda et al. 1999 used ILD data to tune the radius of a spherical model, in a customization method based on anthropometry.
  - All of these need measurements.
- **[U] Schönstein & Katz 2012** studied variability in HRTF ratings. Variability was large, experts were more consistent, and "sense of direction" and "front image quality" were the most useful attributes. This is about selecting HRTF sets, not ITD scaling.
- **Gap:** I found no Spagnol paper on tuning ITD or head radius from listening alone. I found no method that is measurement-free, static-headphone and slider-based.
- **[V] Cue weights can be trained.**
  - ILD weight was about 0.35 (ITD-dominated). Visual-feedback training shifted weights by 0.09 to 0.12, mostly within the first session.
  - Older work found weights vary widely between listeners and resist retraining. These two findings conflict.

## 4. Stimulus choice

- **[V] Frequency and JNDs.** Best listeners reach ITD JNDs around 15 µs for noise bands, clicks and tone bursts between 500 Hz and 1 kHz. Pure-tone ITD sensitivity fades above about 1.5 kHz. ILD JNDs are roughly 0.5 dB at all frequencies. Typical listeners can be far worse, with hundreds of µs and several dB. The extracted PDF text prints "ms", which is a lost µ symbol.
- **[V] Your band edge is risky for ITD.**
  - At 1000 Hz the interaural phase hits 180° near 41° azimuth, using the low-frequency ITD (3r/c)·sin θ.
  - By my own arithmetic with Woodworth and r = 9 cm, the ITD at 50° is about 430 µs. That is about 232° of phase at 1500 Hz and about 139° at 900 Hz.
  - Narrowband noise at 1400–1600 Hz and AM tones reduced confusion on average, but not for every listener.
- **[V] Woodworth underestimates low-frequency ITD.** ITD rises as frequency falls, to a low-frequency asymptote about 50% above the high-frequency value. A fitted "head radius" for 900–1500 Hz noise may therefore come out above 9 cm.
- **[V] Cue trading.**
  - ITD and ILD can be traded to centre an image. Inconsistent pairs produce wider images with secondary locations.
  - Klingel et al. capped ITD-ILD disparity at 25.2° to avoid split images, and note that trading-ratio results depend on which cue the listener adjusts.
- **[V] Dry vs reverberant.** Reverberation raised MAA by about 1–1.6° in front (Dietze, loudspeaker simulation, not headphones). Rakerd & Hartmann 2010, as cited in Klingel et al., found 500 Hz responses follow ILD in rooms. I did not read that original.

## 5. Pitfalls

- **[V abstract] Internalization.** Externalization depends on low-frequency interaural phase below about 1 kHz and on ILD at all frequencies. It also needs realistic spectra in both ears; the interaural difference spectrum alone is not enough. A flat-spectrum ITD/ILD render will probably be heard inside the head.
- **[U] Room and reverb.** A NASA summary of Begault (1992) says reverberation nearly eliminated non-externalized judgments but tended to reduce localization accuracy; reversals were barely affected. I found no numbers for a small room. Begault et al. 2001 (JAES 49(10)) is abstract-only.
- **Front-back.** Constant ITD/ILD contours form cones of confusion. I found no confusion rate for ITD/ILD-only rendering. With HRTFs, head tracking cut weighted front-back confusions from 16.5% (static) to about 6–7%.
- **Trial counts, upper bounds from the studies:**
  - Klingel: 130 practice trials and 446 test trials.
  - Rummukainen: two tracks of up to 120 trials each.
  - Dietze: 18 familiarization runs plus 15 reversals per track.
  - **Gap:** I found no minimum trial count for a one-parameter fit.

## What a simple calibration step should do

**Supported by the verified findings:**
1. Use a left/right comparison against a reference. It is more consistent than absolute pointing, and noise bursts on headphones gave about 1.3° near the front.
2. Randomize the base angle and add a roving offset (about ±10°) so listeners cannot memorize positions.
3. Use broadband or low-pass noise with energy below 1 kHz rather than a 900–1500 Hz band or tones.
4. Expect larger thresholds off-centre (roughly 6–9° at 50–60°, wider with reverb).
5. Report the SD of residuals after removing bias; Klingel's pretest slope was near 1.0.
6. Expect large individual variation and some unusable data. Some listeners will not produce a clean optimum.

**My design suggestions, untested:**
- Fit the slope of reported vs rendered offset around the reference. That removes absolute bias and gives a scale factor.
- Fit separate ITD and ILD scalars.
- Correct low-frequency ITD (about +50%) instead of folding it into a radius.

## Sources

- Dietze, Clapp, Seeber (2024), JASA Express Lett. 4, 054404: https://pubs.aip.org/asa/jel/article/4/5/054404/3293202/Static-and-moving-minimum-audible-angle
- Rummukainen, Schlecht, Habets (2018), JASA 144, EL340: https://pubs.aip.org/asa/jasa/article/144/4/EL340/598936/Self-translation-induced-minimum-audible-angle
- Klingel, Kopčo, Laback (2020, arXiv), Reweighting of binaural localization cues induced by lateralization training: https://arxiv.org/pdf/2007.16121
- Macaulay, Hartmann, Rakerd (2010), The acoustical bright spot and mislocalization of tones, JASA 127: https://pmc.ncbi.nlm.nih.gov/articles/PMC2856510/
- Colburn, Shinn-Cunningham, Kidd, Durlach (2006), The perceptual consequences of binaural hearing, Int J Audiol 45: https://www.cmu.edu/dietrich/psychology/shinn/publications/pdfs/2006/2006intjaud_colburn.pdf
- Gutierrez-Parera, Lopez, Mora-Merchan et al. (2022), ITD individualization by scaling through anthropometric parameters: https://asmp-eurasipjournals.springeropen.com/articles/10.1186/s13636-022-00241-y
- Oberem, Richter, Setzer, Seibold, Koch, Fels (2020), bioRxiv: https://www.biorxiv.org/content/10.1101/2020.03.31.011650v1.full
- Carlile & Leung (2016), The perception of auditory motion, Trends Hear: https://journals.sagepub.com/doi/10.1177/2331216516644254
- Hartmann & Wittenberg (1996), On the externalization of sound images, JASA 99: https://pubs.aip.org/asa/jasa/article-abstract/99/6/3678/751322/On-the-externalization-of-sound-images
- Begault, Wenzel, Anderson (2001), JAES 49(10): https://secure.aes.org/forum/pubs/journal/?elib=10175 (NASA summary: https://human-factors.arc.nasa.gov/groups/acd/projects/reflective_environs.php)
- Härmä, van Dinther, Svedström, Park, Koppens (2012), AES 132, paper 8644: https://aes.org/publications/elibrary-page/?id=16282
- Schönstein & Katz (2012), Variability in perceptual evaluation of HRTFs, JAES 60: https://www.researchgate.net/publication/236213262_Variability_in_Perceptual_Evaluation_of_HRTFs
- Lindau, Estrella, Weinzierl (2010), AES 128: https://www.researchgate.net/publication/228546059_Individualization_of_dynamic_binaural_synthesis_by_real_time_manipulation_of_the_ITD
- Mills (1958), On the minimum audible angle, JASA 30: https://doi.org/10.1121/1.1909553
- Review citing Blauert's localization blur (authors not captured; secondhand): https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2013.00338/full