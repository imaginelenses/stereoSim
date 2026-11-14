
I have partial evidence only so far: a directly read study supports a zero-ITD-reference, left/right adaptive task with 3-down/1-up staircases, but I have not yet assembled sufficient verified evidence for the full requested report.


Bottom line: your ±8–15° scatter is not contradicted by the evidence I could verify. I found no directly read study establishing per-azimuth absolute-slider error for ITD/ILD-only headphone rendering, nor a direct comparison proving reference tasks beat absolute pointing. The strongest verified support is for using a relative left/right reference task with an adaptive staircase, and for calibrating ITD and ILD separately rather than one shared factor.

1. Accuracy

• Verified (read in source): with generic-HRTF headphone stimuli—not ITD/ILD-only—Grose et al. measured median MAA near 4° at a 0° reference and 16° at a 72° reference for 500-Hz narrowband noise. This establishes deterioration away from midline, but does not supply 30°/60° values or absolute placement error.
Grose, Folkerts & Buss (2025), “Minimum Audible Angle and the Acoustic Change Complex Elicited by Azimuthal Shifts in Low-Frequency Sounds,” https://pmc.ncbi.nlm.nih.gov/articles/PMC12536095/
• Verified (read in source): a generic-KEMAR-HRTF headphone absolute-localization study reported overall RMS errors of 25.9° and 27.2° in two young-adult experiments. It included spectral HRTF cues and front/back errors, so it is only a conservative contextual comparison—not evidence for an ITD/ILD-only slider.
Hargreaves et al. (2025), “Pilot Data for a New Headphone-Based Assessment of Absolute Localization in the Assessment of Auditory Processing,” https://pmc.ncbi.nlm.nih.gov/articles/PMC11851885/
• Unverified (secondary only): Grose et al. cite Mills (1958) for best MAA at the midline and worse thresholds at eccentric references, and cite values as low as 1° for wideband midline stimuli from later work. I did not retrieve Mills’s full article, so cannot responsibly give its 0°/30°/60° numbers.
Mills (1958), “On the minimum audible angle,” JASA 30, 237–246, https://doi.org/10.1121/1.1909550
• Not found: directly verified Blauert “localization blur” values by azimuth, or direct ITD/ILD-only absolute-error data at 0°, ±30°, and ±60°.

2. Reference-based tasks

• Verified (read in source): Mayo et al. used a reference-first task: a 0-µs ITD stimulus, 300 ms silence, then a left- or right-leading test. Listeners judged whether the test was left or right of the reference. Thresholds used a 3-down/1-up staircase, began at 2,500 µs, had 10 reversals, used the final 6, and ran 3 tracks per condition. This is a strong implementation precedent for relative discrimination.
Mayo, Saunders & Goupell (2021), “Interaural-time-difference thresholds for broad band-limited pulses are affected by relative bandwidth not temporal envelope sharpness,” https://pmc.ncbi.nlm.nih.gov/articles/PMC8667050/
• Verified (read in source): in Mayo et al.’s broadband-pulse task, approximate ITD thresholds fell from about 220–290 µs at 0.5 ERB to about 65–90 µs at 3 ERB. These are discrimination thresholds, not angular placement errors.
Same source, Fig. 2.
• Verified (read in source): Goddard used a perceptual matching task: listeners adjusted a broadband “pointer” to match ITD-only or ILD-only anchors. Adjustment granularity was 0.01 ms / 10 µs for ITD and 0.5 dB for ILD.
Goddard (2020), “Development of a Perceptual Model for the Trade-off Between Interaural Time and Level Differences for the Prediction of Auditory Image Position,” PhD thesis, http://eprints.hud.ac.uk/id/eprint/35294/1/FINAL%20THESIS%20-%20Goddard.pdf
• Not found: a direct head-to-head study demonstrating lower variance for 2AFC/reference matching than absolute slider placement, or validating 6–15° angular offsets specifically. Relative tasks are better-supported as a measurement method, but superiority over your current task remains unproven from the retrieved evidence.

3. Personalizing without head measurement

• Verified (read in source): Goddard’s matching method requires no body measurement. Seven experienced listeners completed six 30-minute sessions, with 40 trials/session: four repeats at ten anchors from 0–90° in 10° increments. Maximum matched cue values were 1.1–1.4 ms ITD and 23.25–34 dB ILD. Above roughly 45°, perceived positions became increasingly compressed, especially for ILD-heavy cue mixtures.
Goddard (2020), URL above.
• Verified (read in source): Goddard’s fitted cue relationship was approximately 0.017 ms/degree and 0.5 dB/degree over 0–60°, with a combined relation of roughly 33–34 µs/dB. This supports estimating separate listener-specific ITD and ILD mappings, then combining them deliberately rather than fitting one joint scale.
Goddard (2020), URL above.
• Verified (read in source): Gutierrez-Parera et al. estimated an ITD scale from intertragus distance and head perimeter, tested ITD scales of 0.85–1.15 in 3% steps, and used 252 validation stimuli per subject. This is individualized, but it requires anthropometry and loudspeaker-referenced BRIR presentation; it is not a no-measurement headphone calibration.
Gutierrez-Parera et al. (2022), “Interaural time difference individualization in HRTF by scaling through anthropometric parameters,” https://link.springer.com/content/pdf/10.1186/s13636-022-00241-y.pdf
• Unverified (abstract/bibliographic only): Schönstein & Katz’s HRTF-selection method uses an ear photograph; Spagnol & Avanzini’s ILD sphere-radius method uses head dimensions; Bomhardt’s ITD models use head dimensions. None is a no-measurement listening-only method.
Schönstein & Katz (2010), “HRTF selection for binaural synthesis from a database using morphological parameters,” https://hal.science/hal-01789736
Spagnol & Avanzini (2015), “Anthropometric tuning of a spherical head model for binaural virtual acoustics based on interaural level differences,” http://hdl.handle.net/11577/3192485
Bomhardt, Lins & Fels (2016), “Analytical Ellipsoidal Model of Interaural Time Differences for the Individualization of Head-Related Impulse Responses,” https://doi.org/10.17743/jaes.2016.0041

4. Stimulus choice

• Verified (read in source): Ahrens et al. tested 1-ERB noise bands from 442–5,544 Hz, ITDs from −500 to +500 µs in 100-µs steps, and ILDs from −5 to +5 dB in 1-dB steps. ITD weighting was highest at 442 Hz, while the largest ILD weighting was at 5,544 Hz.
Ahrens, Joshi & Epp (2020), “Perceptual Weighting of Binaural Lateralization Cues across Frequency Bands,” https://pmc.ncbi.nlm.nih.gov/articles/PMC7644719/
• Verified (read in source): the same paper states narrowband ITD thresholds are lowest around 700–1,000 Hz, and fine-structure ITD becomes unusable above about 1.5 kHz, where envelope ITD dominates. Thus your 900–1,500 Hz noise is a defensible ITD-calibration stimulus, but it deliberately underrepresents the high-frequency ILD cue.
• Verified (read in source): cue trading is stimulus- and listener-dependent. Goddard reports literature ratios ranging from 2–200 µs/dB, and measured an aggregate relation near 33–34 µs/dB. Do not treat a shared ITD/ILD scale as a perceptually stable invariant.
Goddard (2020), URL above.
• Not found: direct evidence that dry versus reverberant stimuli improve lateral-angle calibration accuracy specifically. The evidence retrieved addresses externalization rather than angular precision.

5. Pitfalls

• Verified (read in source): ITD/ILD headphone stimuli are commonly heard as inside the head rather than externalized. Ahrens et al. explicitly frame their task as lateralization for that reason.
Ahrens, Joshi & Epp (2020), URL above.
• Verified (read in source): reverberation can improve externalization; a review reports improvement with BRIR tails up to roughly 80 ms, with no further gain beyond that in the cited truncation studies. Diotic reverberation had little benefit; interaurally differentiated room cues matter. This is not a direct validation of a particular “small-room reverb” setting for your app.
Best et al. (2020), “Sound Externalization: A Review of Recent Research,” https://pmc.ncbi.nlm.nih.gov/articles/PMC7488874/
• Verified (read in source): ITD/ILD alone cannot resolve front versus back because those cues are shared along a cone of confusion. Your scope restriction to lateral/front imagery should be explicit in the UI.
Picinali & Katz (2022), “System-to-User and User-to-System Adaptations in Binaural Audio,” https://link.springer.com/content/pdf/10.1007/978-3-031-04021-4_4.pdf
• Verified (read in source): no study retrieved establishes a minimum calibration trial count. Existing examples range from Goddard’s 40 trials per session to repeated multi-condition experiments. That supports repeated measures and reliability checks, not a universal required count.

What a simple calibration step should do

• Use a reference-first relative task, preferably left/right-of-reference with an adaptive staircase, instead of relying solely on one absolute slider response.
• Calibrate ITD and ILD independently with separate stimulus bands: low-frequency noise for ITD, high-frequency/broadband content for ILD.
• Use small cue steps initially—about 10 µs ITD and 0.5 dB ILD are directly supported adjustment increments—and adapt them rather than assuming a fixed angular step.
• Include repeated trials at a modest set of lateral anchors; Goddard’s directly read precedent is four repeats × ten anchors, not a proven minimum.
• Keep the task explicitly lateral/front-only. If externalization matters, test a short non-diotic room response separately; do not assume it improves angular accuracy.