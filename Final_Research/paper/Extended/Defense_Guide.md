# Defending the study

**What did you test?** We hid one attack category while training and asked whether the detector could recognize it later. We then tested what happened on other networks. The second test counted all attacks because the categories differ.

**How do the three models work?** E-GraphSAGE learns from connections between computers and examples of known attacks. The autoencoder learns to reconstruct normal traffic and flags large errors. Isolation Forest flags unusual records that are easy to separate. The last two learn from normal examples alone.

**What is TTL?** A packet carries a number that routers reduce as it travels. Different machines or routes can leave different numbers. In our first test, a simple rule above 61 identified every attack. That number has no universal meaning. Removing packet TTL still left strong results in the lab.

**Why is 100% recall insufficient?** A detector that flags everything catches every attack and also interrupts every normal connection. Our transferred autoencoder did exactly that. In the later UNSW test the graph and autoencoder caught all supported attacks but flagged about 25 and 8 per thousand normal flows respectively.

**Why count minutes?** Catching one enormous burst can hide many quiet minutes of missed attacks. Isolation Forest caught 93.65% of BoT-IoT attack flows but averaged 19.75% across minutes containing attacks. Neither number counts distinct incidents.

**What is calibration?** The model assigns scores. A cutoff turns scores into alarms. We used earlier normal target traffic to reset that cutoff before testing. In one direction graph recall rose from zero to about 84%. This requires trusted normal examples and did not work everywhere.

**What is new?** We show how the conclusion changes when we hold flows fixed and change graph context, weighting or alarm thresholds. We cannot claim real zero-day discovery or a universal winner.