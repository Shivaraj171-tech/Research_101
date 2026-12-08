"""Per-flaw explanations ("why it matters") and quizzes for the 25 must-read papers.

WHY[slug][i] explains flaw i of paper_reviews.REST[slug]["audit"]["flaws"] in plain words.
It uses only the facts already in that flaw and general statistics/control reasoning;
it adds no new facts about the paper. QUIZ25 has 3 questions per paper in the same
format as paper_quiz.QUIZ: (question, options, correct index, explanation).
"""

WHY = {
    "dt-cbf-compositions": [
        "A safety filter must always find an allowed input. If the input set is open or unbounded, the best input may not exist, and if it is not convex the problem is no longer a QP. So the 'always solvable as a QP' claim silently depends on assumptions the reader cannot see.",
        "'Least restrictive' is a mathematical claim and needs a proof; 'tractable' is an engineering claim and needs solve times. Mixed-integer programs can grow exponentially with the number of logical terms, so a reader cannot judge real-time use without numbers.",
        "This is a limit of our reading, not a proven error. It means we cannot say whether the simulations support the claims, so the paper should be cited for its theory, not its results.",
    ],
    "soft-robot-contact-cbf": [
        "A barrier must be negative in unsafe states. Squaring h removes the sign: if the robot is already deep inside an obstacle (h very negative), h² is large and the barrier says 'safe'. A safety certificate that approves penetration fails exactly when it matters.",
        "A control barrier function exists to guarantee the safe set is never left (forward invariance). A plot that shows a violation means either the assumptions failed or the implementation differs from the theory, and the paper needs to say which.",
        "Normalised plots hide the force scale, so a reader cannot check whether the force limit (taken from a safety standard) was met in newtons. Without trial counts or variance, one good run cannot be told apart from a typical run.",
        "The headline says the new distance test is faster, but the paper's own table shows the old one is faster at some sizes. A speed claim should state the range where it holds.",
    ],
    "conformal-predictive-safety-filter": [
        "Split conformal prediction is valid when test data look like calibration data. Agents that react to the robot change their behaviour once the filter acts, so the calibration data no longer describe deployment. The coverage promise then becomes approximate, which the authors partly admit.",
        "A relative reduction is (old − new) / old. Here (27 − 15) / 27 = 0.44, so 44%, not 67%. The improvement is real, but the headline number is wrong.",
        "Time to goal and path length are different metrics: a robot can be faster on a longer path. The claim should name the metric that was measured.",
        "With one trained policy, we cannot tell how much of the gain is the method and how much is a lucky training run. The 8 s vs 88 s mismatch suggests a typo or an unstated setting that affects reproducibility.",
    ],
    "conformal-decision-policies": [
        "Bounding the average loss does not bound how many collisions happen, or when. A policy can meet an average target and still collide in a burst. The theorem also relies on constants that are never estimated, so we cannot check whether its conditions hold in the experiments.",
        "One run per setting gives one number with no spread. Collision counts like 0 vs 14 can change a lot from run to run, so we cannot say how reliable the difference is.",
        "Mismatches between caption, text and table (η = 100 vs η ≤ 1; 12 vs 13 collisions) make it unclear which configuration produced the reported result.",
        "The proof assumes the controller sets accelerations, but the implementation sets velocity targets. A guarantee proved for one input type does not automatically carry over to another.",
    ],
    "conformal-risk-control-hri": [
        "The method promises that each step is unsafe with probability at most 1%. Measured violations of 15% and 53% contradict that promise by more than an order of magnitude, so something in the assumptions does not hold in the experiment.",
        "Conformal guarantees cover the quantity that was calibrated. If an LSTM produces a different margin at run time, the deployed margin was never calibrated, so the guarantee does not apply to what actually runs.",
        "Without confidence intervals, a reader cannot tell which differences between methods are beyond chance.",
        "B_k ≥ 0 and h(x_{k+1}) ≥ 0 are different statements unless a step connecting them is proved. Inconsistent method names make the tables hard to match to the text.",
    ],
    "sparc": [
        "The problem statement asks for safety at all future times, but the proof covers only the next step. One-step safety does not imply long-run safety, because a miss can lead to states from which recovery is impossible.",
        "If each of d coordinates is covered with probability 1 − α, the joint region can be covered with probability as low as 1 − dα. A Bonferroni correction (use α/d per coordinate) or joint calibration fixes this.",
        "Exchangeability means calibration and test data are interchangeable. A pedestrian who reacts to the car changes the data once the controller acts, so this assumption is broken by design.",
        "One agent with 1-D dynamics is a narrow test, and we could not read the results section, so we cannot judge the experimental support.",
    ],
    "time-aware-cp-planning": [
        "The union bound subtracts each step's miss probability. With 50 steps at 5% each it gives 1 − 2.5 = −1.5, and a probability bound below 0 says nothing. Long-horizon guarantees need a different form, such as a long-run frequency bound.",
        "Pictures of single runs can show that a method can work, not how often it works. Success rates over many runs, with costs and run times, are needed to compare planners.",
        "A conformal guarantee needs a valid p-value or quantile. An empirical fraction does not have that property, so the step 'c ≥ 1 − α means safe with probability ≥ 1 − α' is not justified.",
        "When the theorem's statement and its proof use different step-size rules, the theorem as written is not proved.",
    ],
    "vidp": [
        "With 20 rollouts, the 95% interval for 14/20 is 48–85% and for 8/20 is 22–61%. The intervals overlap, so the data alone do not rule out that the two methods are close. A significance test or more rollouts would settle it.",
        "'Significantly outperforms' should not cover a task where both methods score 80%. A tie is useful information but not an improvement.",
        "If force is measured only on successful trials, the failures (often where forces spike) are left out. This is survivorship bias: the reported forces look better than what the robot actually did.",
        "70 / 40 = 1.75. 'Nearly doubling' overstates it slightly; the exact ratio is clearer.",
    ],
    "passive-vic-ultrasound": [
        "If the baseline uses gains six times smaller (0.05 vs 0.3), it will respond more slowly no matter what the method is. The comparison then measures tuning, not the idea. Baselines should be tuned to their best, or to equal performance.",
        "A safety claim for a controller that was never tested under disturbance is an assumption, not a result.",
        "Without repeats or variance, small differences between controllers cannot be separated from run-to-run noise.",
        "If fitted parameters are not physical elasticity and viscosity, calling them that invites readers to use them as tissue properties, which the authors themselves say they are not.",
    ],
    "ppt-contact-safe-rl": [
        "'Reliably enforces' suggests the budget is never exceeded, but it is exceeded 2.3–3.1% of the time. The honest claim is a measured overload rate, stated as a frequency.",
        "Without trial counts, an 89% vs 60% success rate could rest on very few trials, and the uncertainty cannot be computed.",
        "When the same baseline is described two ways and hyperparameters are missing, the experiment cannot be reproduced.",
    ],
    "fr-vla": [
        "Contact-rich tasks can damage objects or the robot. A method that uses force as input but never checks force limits leaves the safety question open, especially at contact onset and release where failures cluster.",
        "With 20 trials per cell and no intervals, differences of several points can be noise. The 95% interval for a rate near 60% with n = 20 spans roughly 40 points.",
        "If phase labels are made from force thresholds, the model is partly learning from force signals, so calling it vision-language grounding overstates what vision and language contribute.",
    ],
    "route-guided-cbf-repair": [
        "A 2.5-point average gain is small. Without episode totals or variance, we cannot compute an interval, so the gain may be within noise.",
        "A method that is worse on one suite and slower overall has a trade-off, not a uniform improvement; the abstract should say so.",
        "A single example can illustrate recovery but cannot show how often it happens. Missing gains also prevent reproduction.",
    ],
    "libero-pro": [
        "A drop in success under perturbation shows brittleness. Calling it memorisation is an explanation of the cause, which behaviour alone cannot prove; internal analysis or controlled training data would be needed.",
        "Comparing four task-specific checkpoints for one model with a single checkpoint for another mixes model quality with how it was trained, so the gap is not only about the model.",
        "Three different baseline figures for the same thing make it unclear which reference the drop is measured from.",
    ],
    "libero-plus": [
        "A result from one model is evidence about that model. Saying 'models ignore language' in general needs the test run on all ten models.",
        "Fine-tuning and testing on data from the same perturbation generators rewards learning those generators. A held-out generator would show whether robustness transfers.",
        "A small mismatch (79.5 vs 79.6) is minor but should be corrected so the numbers can be traced.",
    ],
    "r3m": [
        "Choosing the best checkpoint by its evaluation score and then reporting that score picks the luckiest result. This 'winner's curse' biases the number upward; selection should use a separate validation set or a fixed training step.",
        "A frozen encoder answers 'is this a good off-the-shelf feature?', not 'is this better than fine-tuning?'. Without a fine-tuning arm, the second question is open.",
        "The text says about 2% and the table shows 3.0 points. Small, but the table should win and the text should match.",
        "With n = 10 per task, a single success changes the rate by 10 points. No variance and one baseline make the real-robot evidence weak.",
    ],
    "usf-mae": [
        "If the test datasets were seen during pretraining, the model may have learned those exact images. Scores on them then overstate performance on new data. This is the most serious kind of evaluation error.",
        "Single runs with gaps of about 5 F1 points and no intervals cannot show which differences are real.",
        "'Consistently' means every time; losing one of three tasks contradicts it.",
        "MAE usually masks most patches. Masking only 25% is a big change from that default and needs a reason or an ablation.",
    ],
    "rayleigh-deviations": [
        "Real probes have a 3-D beam with diffraction, and our Prop 2 depends on how speckle correlates between frames (second-order statistics). A 1-D, first-order study tells us when the envelope is Rayleigh, not how it decorrelates.",
        "One clinical scan shows the effect can occur in tissue, not how often.",
    ],
    "defcor-net": [
        "If 'truth' comes from an optical-flow estimate, errors in that estimate become part of the target. The network can then match RAFT rather than the real tissue motion.",
        "With six volunteers, frames from the same person in training and test sets make the test easier than a new patient would be. A per-subject split avoids that.",
        "When the standard deviation is larger than the mean for a bounded score like Dice, the distribution is skewed, and the mean alone misleads. Medians with intervals describe it better.",
    ],
    "resus": [
        "If per-pig counts sum to 8,678 but the text says 14,207, readers cannot tell which data were used. Counts must add up for results to be checkable.",
        "'Consistently surpasses' is contradicted if the method loses on three of eight pigs. The fair claim is 'better on average'.",
        "Unlabelled p-values cannot be matched to comparisons, and missing SDs prevent judging spread.",
    ],
    "precise-repositioning": [
        "If the scan stops when Dice falls below 0.95 but typical Dice is 0.94, normal frames will often fall below the threshold and trigger stops when nothing moved. The false-stop rate needs to be measured.",
        "6–7 mm error is 60–70% of the 1 cm acceptance limit. Comparing it with the 37.5 mm probe width makes it look smaller than it is relative to the target.",
        "p = 0.14 means the data did not show a difference, not that there is none. An equivalence test is needed to claim 'no difference'.",
    ],
    "rusopt": [
        "Geometric phantoms have clean surfaces. Skin over anatomy is curved, soft and varies, so accuracy on phantoms may not transfer.",
        "When the objective is a heuristic and its weight and stopping rule are not given, others cannot reproduce or tune it.",
        "A number in the abstract that cannot be found in the results makes readers unsure which figure to trust.",
    ],
    "spinal-dual-agent": [
        "In replayed volumes, the images the agent sees are recorded, not produced by a real probe pressing on a breathing person. Closed-loop errors can compound in ways replay does not show.",
        "Removing about a fifth of the data without stated criteria can make results look better if hard cases were removed.",
        "A young, healthy, male cohort does not represent the patients (e.g. obese) used to motivate the work.",
    ],
    "hase-drl-navigation": [
        "Moving between recorded frames on a grid is not the same as moving a probe on a body. Real contact, pressure and motion change the images.",
        "If only the proposed method gets the stop classifier, part of its gain may come from the classifier, not the navigation policy. Each component should be compared one at a time.",
        "82.91 − 59.64 = 23.27 points, which is below the claimed 40–60% range when measured against the classifier baseline.",
        "Five test subjects with no variance give little information about how results vary across people.",
    ],
    "auto-russ-thyroid": [
        "Agreement between repeated measurements is usually reported with an intraclass correlation (ICC) and confidence intervals. Without them, 'more consistent' is hard to quantify.",
        "p = 0.285 means no difference was detected, not that the robot matches CT. Showing agreement needs an equivalence test or Bland–Altman limits.",
        "Inconsistent definitions of 'expert' make it unclear who was in each group.",
    ],
    "us-quality-fm": [
        "If a model is trained to look good to a metric and then scored with the same metric, it will look good almost by construction. An independent metric or human rating is needed.",
        "Without the number of raters and an agreement statistic, the 72.8% figure cannot be given an interval.",
        "A repeated term in an equation may be a typo, but it changes the formula as written.",
    ],
}

QUIZ25 = {
    "dt-cbf-compositions": [
        ("What does a discrete-time CBF condition like h(k+1) ≥ (1 − γ)h(k) guarantee?", ["The robot reaches its goal", "If h starts non-negative, it stays non-negative", "The QP is always feasible", "The input is minimal"], 1, "It keeps the safe set {h ≥ 0} invariant, given an input that satisfies it exists."),
        ("Why does the 'it is a QP' claim need the input set U to be convex?", ["QPs need convex feasible sets", "To make h smooth", "To reduce solve time only", "It doesn't"], 0, "A quadratic program is a convex problem; a non-convex input set breaks that."),
        ("How are AND/OR/NOT combinations of safe sets encoded?", ["As extra cost terms", "As mixed-integer constraints", "As neural networks", "By sampling"], 1, "Logical combinations become integer variables, which can be expensive to solve."),
    ],
    "soft-robot-contact-cbf": [
        ("Why is b = h² − r² a problem as a barrier?", ["It is not differentiable", "It is non-negative for deep penetration (h ≤ −r)", "It is too conservative", "It ignores velocity"], 1, "Squaring removes the sign, so penetrated states look safe."),
        ("What would fix it?", ["Use h³", "Use a signed barrier such as h − r", "Increase the CBF gain", "Normalise the plot"], 1, "A signed barrier stays negative inside the obstacle."),
        ("What does the paper's own Table I show about speed?", ["DCSAT is always faster", "Plain SAT is faster at N = 8 and 16", "Both are equal", "No timing reported"], 1, "0.007 vs 0.023 ms at N = 8: the old test is faster there."),
    ],
    "conformal-predictive-safety-filter": [
        ("Failures fall from 27 to 15. What is the relative reduction?", ["67%", "44%", "12%", "56%"], 1, "(27 − 15)/27 = 0.44."),
        ("Why can reactive agents break split conformal coverage?", ["They move too fast", "Filtering changes their behaviour, so test data differ from calibration data", "LSTMs are biased", "δ is too small"], 1, "Coverage needs calibration and test data to be exchangeable."),
        ("Which tool adapts to that kind of shift online?", ["Bonferroni", "Adaptive conformal inference (ACI)", "Dropout", "Bootstrap"], 1, "ACI updates its level from observed misses, without exchangeability."),
    ],
    "conformal-decision-policies": [
        ("What does their theorem bound?", ["Number of collisions", "Average loss over time", "Time to goal", "Maximum force"], 1, "The authors state it does not guarantee collision avoidance."),
        ("Collisions went from 14 to 0 at target −0.4. What is missing to trust it?", ["A larger robot", "Repeated runs with variance", "A new dataset", "Nothing"], 1, "One run per setting gives no spread."),
        ("What happened at target +0.4?", ["0 collisions", "18 collisions", "Run failed", "Not tested"], 1, "Safety depends strongly on the target setting."),
    ],
    "conformal-risk-control-hri": [
        ("The guarantee is α = 0.01 per step. What were realised multi-agent safety violations?", ["0.5%", "3.0%", "53.2%", "1%"], 2, "Far above the promised 1%."),
        ("Why doesn't the CRC guarantee cover the deployed LSTM margin?", ["LSTMs are slow", "The LSTM output was never calibrated", "α is too small", "It does cover it"], 1, "Guarantees apply to the calibrated quantity, not a replacement."),
        ("Goal success changed from 96.4% to 84.8%. What does this show?", ["No trade-off", "Safety was bought with lower task success", "A bug", "Nothing"], 1, "Fewer collisions came with lower goal success."),
    ],
    "sparc": [
        ("Each of 2 coordinates has 95% coverage. Worst-case joint coverage?", ["95%", "90%", "97.5%", "99%"], 1, "Union bound: 1 − 2 × 0.05 = 0.90."),
        ("What correction fixes it?", ["Use α/d per coordinate (Bonferroni)", "Use more data only", "Square α", "None needed"], 0, "Splitting α across d coordinates restores joint 1 − α."),
        ("The proof covers which time?", ["All future times", "Only the next step t + 1", "The goal time", "None"], 1, "The problem asks for all t′ > t."),
    ],
    "time-aware-cp-planning": [
        ("Union bound with 50 steps at 95% each?", ["0.95", "0.077", "−1.5", "0.5"], 2, "1 − 50 × 0.05 = −1.5: vacuous."),
        ("Why are qualitative figures not enough?", ["They are low resolution", "They show one run, not how often it works", "They are copyrighted", "They are fine"], 1, "Success rates over many runs are needed."),
        ("Which bound form stays meaningful over long horizons?", ["Per-step union bound", "Long-run frequency bound", "Max bound", "None exists"], 1, "Our Thm 4 uses a frequency bound for this reason."),
    ],
    "vidp": [
        ("Wilson 95% CI for 14/20?", ["65–75%", "48–85%", "22–61%", "70% exactly"], 1, "Small n gives wide intervals."),
        ("Peg-in-hole result vs stiff baseline?", ["80% vs 40%", "80% vs 80%", "100% vs 80%", "Not tested"], 1, "A tie, despite 'significantly outperforms'."),
        ("Why is reporting forces only from successes biased?", ["Successes are rarer", "Failures, where forces spike, are left out", "Forces are noisy", "It isn't"], 1, "Survivorship bias."),
    ],
    "passive-vic-ultrasound": [
        ("Baseline kp vs others?", ["0.3 vs 0.05", "0.05 vs 0.3", "Equal", "Not given"], 1, "A six-times smaller gain makes the baseline slower by tuning alone."),
        ("What does an energy tank do?", ["Stores ultrasound gel", "Limits energy the controller injects, keeping it passive", "Cools the motor", "Measures force"], 1, "It caps injected energy."),
        ("Which tissue model is fitted?", ["Hertz", "Hunt–Crossley", "Kelvin–Voigt only", "None"], 1, "Fitted per location and interpolated with a Gaussian process."),
    ],
    "ppt-contact-safe-rl": [
        ("How often does overload still occur?", ["Never", "2.3–3.1% of the time", "50%", "Unknown"], 1, "So 'reliably enforces' overstates it."),
        ("Real maze success, PPT vs step-wise baseline?", ["89% vs 60%", "60% vs 89%", "95% vs 90%", "Equal"], 0, "A real gain, but trial counts are missing."),
        ("What does PPO learn here?", ["Raw torques", "Residual updates to ProMP weights", "Stiffness only", "A world model"], 1, "Corrections on top of movement primitives."),
    ],
    "fr-vla": [
        ("Mean success of FR-VLA?", ["37.5%", "58.3%", "80%", "20.8%"], 1, "About 21 points over the best baseline."),
        ("What is missing for contact safety?", ["Language input", "Force limits and safety analysis", "A camera", "More demos"], 1, "Failures cluster at contact onset and release."),
        ("Why is 'vision-language grounding' partly overstated?", ["Labels come from force thresholds", "It uses no images", "It uses GPT", "It isn't"], 0, "Phase labels are force-derived."),
    ],
    "route-guided-cbf-repair": [
        ("Average SafeSuccess gain over AEGIS?", ["+25 points", "+2.5 points", "−2.5 points", "0"], 1, "47.19 → 49.69."),
        ("Goal suite result?", ["Better", "Worse on all three metrics", "Same", "Not run"], 1, "73.75 → 67.5 SafeSuccess."),
        ("What kind of safety does it handle?", ["Contact force", "Kinematic collision with known ellipsoids", "Delay", "Thermal"], 1, "No contact force or delay."),
    ],
    "libero-pro": [
        ("pi0.5 success when object positions change?", ["0%", "38%", "90%", "76%"], 1, "OpenVLA and pi0 fall to 0%."),
        ("Why is 'memorisation' not proven?", ["It's inferred from behaviour only", "They used too much data", "pi0 is closed", "It is proven"], 0, "Behaviour shows brittleness, not its cause."),
        ("What makes the model comparison unequal?", ["Different robots", "OpenVLA used four suite-specific checkpoints, pi0 one", "Different cameras", "Nothing"], 1, "Training setup differs between models."),
    ],
    "libero-plus": [
        ("OpenVLA success with camera moved?", ["76.5%", "38%", "1.1%", "50%"], 2, "Camera viewpoint is the most damaging factor."),
        ("The 'ignores language' claim was tested on how many models?", ["10", "3", "1", "0"], 2, "Only OpenVLA-OFT."),
        ("What would show robustness really transfers?", ["Same generators for train and test", "A held-out perturbation generator", "More epochs", "Bigger model"], 1, "Avoids learning the generator itself."),
    ],
    "r3m": [
        ("Why is picking the best checkpoint by evaluation score optimistic?", ["It picks the luckiest result", "It's slower", "It uses less data", "It isn't"], 0, "Winner's curse: max of noisy scores is biased up."),
        ("Franka Kitchen success R3M vs MoCo-Ego4D?", ["53.1 vs 42.0", "42.0 vs 53.1", "62.4 vs 27", "Equal"], 0, "R3M wins in simulation."),
        ("Real-world n per task?", ["100", "50", "10", "1"], 2, "One success changes the rate by 10 points."),
    ],
    "usf-mae": [
        ("Most serious flaw?", ["Slow training", "Test datasets appear in the pretraining list", "Small images", "Too few epochs"], 1, "Possible leakage inflates scores."),
        ("Where does UltraSam beat USF-MAE?", ["BUS-BRA", "MMOTU-2D", "GIST514", "Nowhere"], 0, "87.5 vs 81.6 F1."),
        ("What split prevents patient leakage?", ["Random frame split", "Patient-level split", "Time split", "No split"], 1, "Frames from one patient stay on one side."),
    ],
    "rayleigh-deviations": [
        ("Roughly how many scatterers per pulse width give Rayleigh statistics?", ["1", "About 5 or more", "Exactly 2", "100+ only"], 1, "Fewer gives pre-Rayleigh statistics."),
        ("A strong coherent component gives which distribution?", ["Gaussian", "Rician", "Uniform", "Poisson"], 1, "Rician, rather than Rayleigh."),
        ("Why does this matter for our Prop 2?", ["It sets the probe force", "Prop 2's noise model assumes fully developed speckle", "It doesn't", "It defines the CBF"], 1, "Envelope statistics are a likely cause of the 1.2–1.5× gap we found."),
    ],
    "defcor-net": [
        ("Dice at 6 N, before vs after correction?", ["82.6 → 14.3", "14.3 → 82.6", "50 → 60", "Not reported"], 1, "A large improvement."),
        ("What is the 'ground truth' displacement?", ["Marker tracking", "RAFT optical flow", "MRI", "CT"], 1, "An estimate, not an independent measurement."),
        ("SD larger than the mean on Dice suggests what?", ["A skewed distribution; prefer medians", "A bug", "Perfect results", "Nothing"], 0, "Dice is bounded, so large SD means skew."),
    ],
    "resus": [
        ("Average IoU of RESUS vs plain U-Net?", ["0.638 vs 0.557", "0.557 vs 0.638", "0.9 vs 0.5", "Equal"], 0, "Best on average."),
        ("On how many pigs does RESUS trail?", ["0", "3 (pigs 2, 5, 6)", "8", "1"], 1, "So 'consistently' is too strong."),
        ("Which split did they use?", ["Random", "Leave-one-pig-out", "None", "Time-based"], 1, "A good choice worth copying."),
    ],
    "precise-repositioning": [
        ("Stop threshold vs mean segmentation Dice?", ["0.95 vs 0.94", "0.90 vs 0.99", "Equal", "Not given"], 0, "Normal frames may trigger false stops."),
        ("What does p = 0.14 tell you?", ["The cases are equal", "No difference was detected; not proof of equality", "A big difference", "Nothing at all"], 1, "Equivalence needs its own test."),
        ("Repositioning errors?", ["0.6 and 0.7 mm", "6.1 and 6.9 mm", "61 and 69 mm", "Not reported"], 1, "Within the 1 cm limit."),
    ],
    "rusopt": [
        ("What does the objective reward?", ["Image brightness", "Force aligned with the probe axis", "Speed", "Low force"], 1, "A force-based heuristic."),
        ("How does error change with search range?", ["Falls", "Grows (1.35° at ±5° to 3.49° at ±15°)", "Constant", "Not reported"], 1, "Larger search, larger error."),
        ("What is missing?", ["Bayesian optimisation", "Anatomical or in-vivo tests", "A force sensor", "A robot"], 1, "Geometric phantoms only."),
    ],
    "spinal-dual-agent": [
        ("Error on a new subject vs same subject?", ["Similar", "Roughly 2.5× larger (12.9 vs 5.2 mm)", "Smaller", "Not tested"], 1, "Generalisation is the hard part."),
        ("Why is replay evaluation optimistic?", ["Frames are recorded, not produced by a real probe in closed loop", "Too many frames", "DQN is old", "It isn't"], 0, "Closed-loop errors compound."),
        ("What fraction of volumes was excluded?", ["0%", "About 20% (10 of 51)", "50%", "5%"], 1, "Without stated criteria."),
    ],
    "hase-drl-navigation": [
        ("MS-DQN reachability?", ["59.64%", "82.91%", "36.97%", "100%"], 1, "Best, in a replay grid."),
        ("Why is the comparison confounded?", ["Different subjects", "Only MS-DQN has the stop classifier", "Different robots", "It isn't"], 1, "Compare one component at a time."),
        ("Gain over the classifier baseline?", ["40–60 points", "23.27 points", "0", "82.91 points"], 1, "82.91 − 59.64."),
    ],
    "auto-russ-thyroid": [
        ("Classifier-output COV: robot vs physicians?", ["0.29 vs 0.74–2.01", "2.01 vs 0.29", "Equal", "Not reported"], 0, "Lower is more repeatable."),
        ("What statistic is missing for 'observer consistency'?", ["Mean", "ICC with confidence intervals", "Median", "Accuracy"], 1, "Standard for agreement."),
        ("What force did the robot hold?", ["2.0 N", "20 N", "0.2 N", "10 N"], 0, "A realistic neck-scanning level."),
    ],
    "us-quality-fm": [
        ("Agreement with clinicians: theirs vs VGG-LPIPS?", ["72.8% vs 47.2%", "47.2% vs 72.8%", "Equal", "90% vs 50%"], 0, "A clear gain."),
        ("Why is the super-resolution evaluation circular?", ["It uses the same backbone it was trained against", "It uses clinicians", "It has no data", "It isn't"], 0, "Score by an independent metric."),
        ("What is missing to put an interval on 72.8%?", ["The rater count", "The image size", "The GPU", "Nothing"], 0, "n is needed for a CI."),
    ],
}
