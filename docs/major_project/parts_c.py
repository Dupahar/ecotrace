"""Chapters 7 and 8 and the appendices."""


def build(r):
    ch7(r)
    ch8(r)


# ======================================================================= CHAPTER 7
def ch7(r):
    r.chapter(7, "Results and Discussion")
    r.p("This chapter reports what the 76 respondents said, what the model shows when their answers drive it, and what a "
        "pickup service would need to earn to cover its costs. Each survey share is given with its count and a Wilson 95% "
        "confidence interval (CI). Because the sample is a young convenience sample below the planned size (Section 3.3), "
        "the figures describe this group of respondents and indicate, rather than establish, the situation in Jammu.")

    r.h2("7.1 Stored Devices and Current Behaviour")
    r.p("Fifty-seven respondents (75.0%, CI 64.2–83.4%) report at least one unused, damaged or unwanted device at home, "
        "14 report none and 5 are not sure ({f:stored}). Converting the bands to their midpoints gives the mean in {e:mean}, "
        "computed over the 71 respondents who gave a band.")
    r.fig("stored", "f7_stored.png", "Unused or damaged devices stored at home (Q3)", 5.6)
    r.eq("mean", "(14×0 + 22×1.5 + 18×4 + 12×8 + 5×12) / 71 = 261 / 71 = 3.68 devices")
    r.p("The bootstrap 95% interval is 2.90 to 4.54 devices (5,000 resamples). The top band has no upper limit, so its value "
        "of 12 is an assumption; using 11 or 15 instead gives means of 3.61 and 3.89, so the conclusion does not depend on "
        "it. Read plainly, a typical respondent's household holds three to four devices that could enter a collection "
        "system today.")
    r.p("{f:habits} shows what respondents usually do with old devices. Keeping them at home (50 respondents, 65.8%) and "
        "repairing them (39, 51.3%) dominate. Fifteen (19.7%) sell to scrap dealers and 13 (17.1%) throw some away with "
        "regular waste. Only 4 respondents (5.3%, CI 2.1–12.8%) usually give devices to an authorised recycler. Counting "
        "scrap dealers and second-hand buyers together, 23 respondents (30.3%) use an informal or resale route. The formal "
        "channel is almost absent from current behaviour, which agrees with the regional picture in Section 1.2.")
    r.fig("habits", "f7_habits.png", "What respondents usually do with old devices (Q4, multiple answers)", 6.0)

    r.h2("7.2 Barriers to Disposal")
    r.p("Concern about personal data is the most common main barrier: 23 respondents (30.3%, CI 21.1–41.3%) chose it, "
        "ahead of “I may need them in the future” (16, 21.1%) and “no particular reason” (14, 18.4%) "
        "({f:barriers}). Not knowing where to recycle was chosen by 9 (11.8%), residual value by 5 (6.6%) and distance by only "
        "2 (2.6%). The low weight of distance as a stated barrier should not be read as indifference to convenience; the "
        "channel questions below show the opposite. A likely reading is that people who would have to travel simply do "
        "nothing, and describe that as “no particular reason” or “may need them”.")
    r.fig("barriers", "f7_barriers.png", "Main reason for not disposing of or recycling old devices (Q5, single answer)", 6.0)

    r.h2("7.3 Motivators and Desired Features")
    r.p("Free doorstep collection is the leading motivator (34 respondents, 44.7%), followed by nearby collection centres "
        "(30.3%), instant cash or UPI payment (28.9%), exchange offers (27.6%) and secure data deletion (23.7%) "
        "({f:motfeat}). Among platform features, locating the nearest centre (56.6%) and booking a doorstep collection "
        "(55.3%) lead, with secure data-deletion confirmation third (31.6%). Recycling certificates or reward points "
        "motivate almost nobody (3.9%).")
    r.fig("motfeat", "f7_motivators_features.png", "Motivators (Q7, up to two) and most useful platform features (Q11, up "
          "to three)", 6.3)
    r.p("Because 19 respondents ticked more options than allowed, we repeated the analysis for the 57 who stayed within the "
        "limits ({f:robust}). Free doorstep collection barely moves (44.7% to 42.1%) and the two leading features stay on top. "
        "Instant cash, however, falls from 28.9% to 15.8% and data deletion from 23.7% to 14.0%. The convenience finding "
        "survives the check; the pull of cash and of deletion as motivators is weaker than the headline figures suggest, "
        "because much of it came from respondents who ticked almost everything.")
    r.fig("robust", "f7_robustness.png", "Robustness check: shares among all respondents and among the 57 who respected "
          "the choice limits", 5.8)

    r.h2("7.4 Channel Preference, Distance and Willingness")
    r.p("Free doorstep pickup is the preferred method for 44 respondents (57.9%, CI 46.7–68.4%), far ahead of a nearby "
        "collection centre (22.4%) and an authorised recycling centre (11.8%); retail, college and municipal points together "
        "attract 6 respondents ({f:chdist}). On distance, 23 would travel within 1 km, 25 between 1 and 3 km, 8 between 3 and "
        "5 km and 20 chose “Prefer doorstep pickup”. Combining the two questions, 49 respondents (64.5%, CI "
        "53.3–74.3%) want doorstep service, and no respondent offered to travel more than 5 km.")
    r.fig("chdist", "f7_channel_distance.png", "Preferred collection method (Q8) and distance willing to travel (Q9)", 6.3)
    r.p("Willingness to use a free authorised service is high ({f:willing}): 32 answered “Definitely yes” and 34 "
        "“Probably yes”, a total of 66 (86.8%, CI 77.4–92.7%). An exact binomial test rejects the hypothesis "
        "that the willing share is 50% or less (p = 1.5 × 10⁻¹¹). The same test does not show that "
        "doorstep preference alone exceeds one half (44 of 76, p = 0.10), so the statement we can make is that doorstep "
        "pickup is the largest single choice, not that a majority would insist on it.")
    r.fig("willing", "f7_willingness.png", "Willingness to use a free, authorised local collection service (Q10); numbers "
          "inside bars are respondent counts", 6.0)

    r.h2("7.5 Demand Funnel")
    r.p("Stated willingness is not demand. To size the realistic first market, we combined three conditions: the household "
        "stores devices, would use the service, and wants doorstep pickup ({f:funnel}). Of 76 respondents, 57 store devices, "
        "51 of those would use the service, and 30 of those want doorstep pickup: 39.5% of the sample (CI 29.2–50.7%). "
        "Only 13 (17.1%) meet all three conditions and also answered “Definitely yes”. This narrowing, from 87% "
        "willing to 17% firmly committed doorstep users, is the clearest way to see why the conversion assumption dominates "
        "the model.")
    r.fig("funnel", "f7_funnel.png", "Demand funnel from all respondents to firmly committed doorstep users", 6.0)

    r.h2("7.6 Exploratory Tests of Association")
    r.p("The BBA analysis proposed several relationships, for example that respondents worried about data would be drawn by "
        "secure deletion, or that familiarity with e-waste would raise willingness. {t:assoc} reports Fisher's exact tests "
        "for six such pairs.")
    r.table("assoc", "Exploratory 2 × 2 tests (n = 76; outcome share in each group; Fisher's exact test, two-sided)",
            ["Grouping → outcome", "Group A", "Group B", "Odds ratio", "Fisher p", "χ² (p)", "Cramér's V"], [
                ["Familiar (very/somewhat) vs less familiar → willing", "50/56 (89.3%)", "16/20 (80.0%)", "2.08", "0.440", "1.11 (0.292)", "0.12"],
                ["Main barrier is data vs other barrier → chose data deletion as motivator", "6/23 (26.1%)", "12/53 (22.6%)", "1.21", "0.774", "0.11 (0.746)", "0.04"],
                ["Aged 18–24 vs other ages → wants doorstep", "32/50 (64.0%)", "17/26 (65.4%)", "0.94", "1.000", "0.01 (0.905)", "0.01"],
                ["Aged 18–24 vs other ages → willing", "43/50 (86.0%)", "23/26 (88.5%)", "0.80", "1.000", "0.09 (0.763)", "0.04"],
                ["Stores 3 or more vs 0–2 devices → wants doorstep", "21/35 (60.0%)", "24/36 (66.7%)", "0.75", "0.627", "0.34 (0.560)", "0.07"],
                ["Keeps devices at home vs does not → willing", "44/50 (88.0%)", "22/26 (84.6%)", "1.33", "0.728", "0.17 (0.679)", "0.05"],
            ], widths=[2.2, 0.85, 0.85, 0.55, 0.55, 0.75, 0.55], font=8.8, align="lrrrrrr")
    r.p("None of the six associations is significant at the 0.05 level, and every Cramér's V is 0.12 or less. Spearman "
        "correlations agree: familiarity and willingness ρ = 0.08 (p = 0.47, n = 76); stored stock and willingness "
        "ρ = −0.15 (p = 0.21, n = 71). Two of the tables have an expected cell count below 5 (minimum 2.6 and 3.4), "
        "which is why Fisher's exact test, not the chi-square approximation, is the primary result.")
    r.p("These null results must be read with the sample size in mind. With 20 less-familiar respondents, a difference of "
        "nine percentage points in willingness cannot be distinguished from chance. The one result with a clear practical "
        "message is the second row: people whose main barrier is data were not noticeably more likely to pick data deletion "
        "as a motivator (26.1% against 22.6%). One possible explanation is that a promise of deletion does not convince "
        "someone who distrusts the process; what might convince them is evidence that deletion happened. EcoTrace therefore "
        "treats certified wiping as a way to remove a barrier, supported by a verifiable record, rather than as an "
        "incentive, and the pilot should test whether this works.")

    r.h2("7.7 Simulation Results")
    r.h3("7.7.1 Scenario comparison")
    r.p("{t:scen} and {f:scen} compare five preset scenarios in the first-version model (2,000 households on a synthetic "
        "10 × 10 km area, 90 days, 20 runs). Values are means across runs with the 5th to 95th percentile range. "
        "Participation is the share of households holding devices that handed them in.")
    r.table("scen", "Scenario outcomes in the first-version model (2,000 households, 90 days, 20 runs)",
            ["Scenario", "Devices collected, mean (P5–P95)", "Participation", "Mean doorstep wait (days)", "Cancelled requests"], [
                ["A: status quo, 3 drop-off centres", "1,700 (1,545–1,884)", "28.2%", "0.00", "0"],
                ["B: 6 optimised centres", "2,067 (1,879–2,220)", "33.2%", "0.00", "0"],
                ["C: 3 centres + doorstep pickup (1 van, 10 pickups/day)", "4,472 (4,279–4,664)", "65.3%", "0.23", "0"],
                ["D: C + instant cash + certified data deletion", "5,257 (5,067–5,531)", "75.3%", "2.41", "3.3"],
                ["E: D with 2 vans", "5,457 (5,230–5,607)", "78.0%", "0.00", "0"],
            ], widths=[2.3, 1.35, 0.8, 0.8, 0.75], font=9.3, align="lrrrr")
    r.fig("scen", "f7_scenarios.png", "Devices collected in 90 days by scenario (first-version model)", 5.6)
    r.p("Doubling the number of drop-off centres (A to B) adds 367 devices, an increase of 22%. Adding doorstep pickup to "
        "the original three centres (A to C) adds 2,772 devices and more than doubles participation (28.2% to 65.3%). The "
        "reason is visible in the survey: 20 respondents chose “Prefer doorstep pickup” as their travel distance "
        "and are modelled as travelling at most 0.5 km, so no realistic number of centres reaches them. Incentives (D) raise "
        "collections further, but with one van the queue builds up, the mean wait reaches 2.4 days and a few requests are "
        "cancelled; a second van (E) removes the queue. The ranking of scenarios is stable across runs: the P5–P95 "
        "ranges of A, B and C do not overlap.")
    r.h3("7.7.2 Operations on real geography")
    r.p("The live twin on real buildings confirms the pattern and adds operational detail. At default assumptions, three "
        "optimised centres plus doorstep pickup with two vans collect 6,924 devices from 3,000 households in 30 days "
        "(Section 6.6). Two vans make 21.5 pickups per van-day at 91% utilisation, travelling about 5.0 km and collecting "
        "about 31.6 kg per pickup ({t:fleet}). The kilograms per pickup are driven by the assumed 45 kg for each "
        "refrigerator or washing machine, so Section 7.8 also tests much lighter loads. The sensitivity analysis (Section "
        "6.6) shows that these operational results are far less uncertain than the behavioural assumption that converts "
        "stated willingness into action.")

    r.h2("7.8 Unit Economics of a Pickup Van")
    r.p("A collection service is free to households in every question the survey asked, so its revenue must come from the "
        "material: what a registered recycler pays per kilogram, minus anything paid to the household. Since no registered "
        "recycler operates in the UT {c:cpcb_ngt2025} and we could not verify a delivered price, we compute the margin per "
        "kilogram at which one van breaks even, rather than assuming a price.")
    r.h3("7.8.1 Daily cost of one van")
    r.p("The model uses one electric cargo three-wheeler with a driver and a helper. Wages are the Jammu and Kashmir "
        "statutory minimum for semi-skilled and unskilled workers (₹400 and ₹311 per day) {c:jk_wages2022}, "
        "multiplied by 1.5 as an assumed premium for retention. The vehicle's listed ex-showroom price of ₹3,48,448 "
        "{c:drivespark} is spread over 1,500 operating days (five years of 300 days). Running costs and sundries are assumed. "
        "The daily fixed cost F is given by {e:fixed}.")
    r.eq("fixed", "<i>F</i> = (400 + 311) × 1.5 + 3,48,448 / 1,500 + 150 + 50 = 1,066.5 + 232.3 + 200 = ₹1,499 per day")
    r.h3("7.8.2 Break-even margin")
    r.p("With e the energy cost per km (₹1, assumed), d the km per pickup, P the pickups per van-day, w the kilograms "
        "per pickup and h the cost of aggregation and freight to a recycler outside the UT (₹4 per kg, assumed), the "
        "break-even net margin per kilogram is given by {e:breakeven}.")
    r.eq("breakeven", "<i>m</i>* = ( <i>F</i> + <i>e d P</i> ) / ( <i>P w</i> ) + <i>h</i>")
    r.p("In the base case the twin gives P = 21.47, w = 31.64 and d = 5.03, so m* = (1,498.8 + 1 × 5.03 × 21.47) "
        "/ (21.47 × 31.64) + 4 = 1,606.9 / 679.4 + 4 = ₹6.4 per kg. In a pessimistic case with half the conversion "
        "(P = 11.16, d = 9.22) and only 10 kg per pickup, m* = (1,498.8 + 102.9) / 111.6 + 4 = ₹18.4 per kg. {t:grid} "
        "and {f:breakeven} show the full grid.")
    r.table("grid", "Break-even net margin per kg for one van (₹/kg)",
            ["Pickups per van-day", "5 kg/pickup", "10 kg/pickup", "20 kg/pickup", "31.6 kg/pickup"], [
                ["10", "35.0", "19.5", "11.7", "8.9"],
                ["15", "25.0", "14.5", "9.2", "7.3"],
                ["21.5", "18.9", "11.5", "7.7", "6.4"],
                ["30", "15.0", "9.5", "6.7", "5.7"],
            ], widths=[1.4, 1.1, 1.1, 1.1, 1.2], align="rrrrr")
    r.fig("breakeven", "f7_breakeven.png", "Break-even net margin per kg as a function of pickups per van-day", 5.4)
    r.p("Two reference points help to read these numbers, although neither is a recycler's delivered price. An informal "
        "scrap buyer's published rate card in Delhi lists e-waste at ₹20 per kg paid to households "
        "{c:kabadiwala_rates}, which suggests that buyers further down the chain value the material above that. Registered "
        "recyclers also earn EPR certificates whose floor price is ₹22 to ₹34 per kg for consumer and IT equipment "
        "{c:cpcb_ec2024}. A margin of ₹6 to ₹18 per kg therefore looks plausible, but the deciding number is still "
        "unknown and must be obtained as written quotes from registered recyclers.")
    r.p("A sanity check keeps the base case honest. One van at 21.5 pickups and 31.6 kg per pickup for 300 days would "
        "collect 21.5 × 31.6 × 300 ≈ 2,04,000 kg, or about 204 tonnes a year. A rough estimate of the annual "
        "flow for the JMC area, its projected 2016 population of 6,89,203 {c:jmc_csp} times the UT average of 0.90 kg per "
        "person {c:jkpcc2024}, is about 620 tonnes. One van taking a third of the city's flow is unlikely, so the 31.6 kg "
        "figure is probably high and the 10 kg column of {t:grid} is the safer basis for planning. The cost model also "
        "leaves out management salaries, storage space, marketing and data-wiping equipment.")

    r.h2("7.9 Findings Against the Objectives")
    r.table("objs", "Summary of findings against the objectives", ["Objective", "Main finding", "Evidence"], [
        ["1. Attitudes and barriers", "Storage at home is the norm (75.0% store devices; 65.8% usually keep them); data concern is the top barrier (30.3%)", "Sections 7.1, 7.2"],
        ["2. Privacy, value and incentives", "Convenience outweighs money once over-limit answers are removed (cash 15.8%); data-concerned respondents do not favour deletion as a motivator; residual value is rarely the main barrier (6.6%)", "Sections 7.2, 7.3, 7.6"],
        ["3. Channel, distance, convenience", "Doorstep pickup preferred by 57.9%; 64.5% want doorstep service; nobody offers to travel beyond 5 km", "Section 7.4"],
        ["4. Logistical constraints", "One van saturates at default conversion (99% utilisation, 243 cancellations); fleet need depends on conversion; no registered recycler in the UT adds freight", "Sections 6.8, 7.8"],
        ["5. Behaviour and operations", "Conversion from intention to action moves collections more than any operational parameter (3,539 to 8,431 devices)", "Sections 6.6, 6.7"],
        ["6. Digital twin", "Survey-driven twin on 263,572 real footprints with live bookings and GPS; verified by 15 engine tests", "Chapters 4–6"],
        ["7. Interactive dashboard", "Survey dashboard, live twin with A | B comparison and sensitivity analysis, and operations console delivered and deployed", "Chapter 5"],
    ], widths=[1.4, 3.4, 1.1], font=9.3)

    r.h2("7.10 Discussion")
    r.p("<b>Convenience is the strongest signal.</b> Doorstep pickup is the preferred channel, the leading motivator, and "
        "the option that survives the robustness check, and in the model it more than doubles collections. This agrees with "
        "the weight that earlier studies gave to the convenience of facilities and services {c:wang2011,saphores2006}. For "
        "Jammu it suggests that adding drop-off points, the cheapest-looking expansion, will reach fewer households than a "
        "scheduled doorstep service.")
    r.p("<b>Money matters less than it first appears.</b> Cash looked like a major motivator in the raw counts, but most of "
        "that support came from respondents who ticked too many boxes. The survey framed every service as free, and we did "
        "not measure willingness to pay or the size of payout that would move people. The cash finding is therefore open, "
        "and an A/B test of a small payout against a free service belongs in the pilot.")
    r.p("<b>Data trust is a barrier, not a selling point.</b> Data concern is the most common barrier, yet the people who "
        "hold it did not pick deletion as a motivator more often than others. In terms of the theory of planned behaviour, "
        "data worry reduces perceived control over a safe outcome {c:ajzen1991}; a promise does not restore that control, "
        "but a record that can be checked independently might. This is the reasoning behind the HMAC-signed collection "
        "record and the public verification page.")
    r.p("<b>The intention gap is the central uncertainty.</b> 86.8% are willing, yet only 17.1% are firmly committed "
        "doorstep users with devices to give. The sensitivity analysis turns this into an operational statement: the "
        "conversion assumption moves collections by almost 4,900 devices, more than the survey resampling and far more than "
        "any vehicle parameter. The model is most useful now as a tool for deciding what to measure first.")
    r.p("<b>What kind of twin this is.</b> In Kritzinger's terms {c:kritzinger2018}, EcoTrace is a digital model when it runs "
        "on synthetic demand and a digital shadow when live bookings and van positions flow into it. It is not yet a full "
        "twin, because decisions do not flow back automatically; a natural next step would be for the twin to propose van "
        "assignments that the dispatcher approves.")
    r.p("<b>Position in the local system.</b> JMC already operates door-to-door e-waste vehicles and drop-off centres "
        "{c:jmc_vehicles2026,jmc_rrr}. The results suggest that the gap is less about vehicles than about booking, routing, "
        "data assurance and a documented hand-over to registered recyclers, which is the layer EcoTrace provides. A "
        "partnership is therefore a more realistic path than competition with a free municipal service.")

    r.h2("7.11 Limitations")
    r.bullets([
        "<b>Sample.</b> 76 responses, 30% of the target, from a convenience sample in which 65.8% are aged 18–24 and 71.1% "
        "live in Jammu district. Results are indicative for young, connected households, not representative of Jammu.",
        "<b>Stated, not revealed, behaviour.</b> The survey measures intentions about a free service; no question measured "
        "willingness to pay or actual past disposal volumes.",
        "<b>Instrument issues.</b> Choice limits were not enforced on two questions and the distance question mixed a scale "
        "with a channel option; both were handled in analysis but reduce precision.",
        "<b>Assumptions.</b> Conversion rates, incentive lifts, device weights, speeds, wage premium, vehicle running cost and "
        "freight are assumptions ({t:assump} and {t:costin}).",
        "<b>Model scope.</b> Costs beyond one van, emissions, recycler capacity, traffic by time of day and the informal "
        "sector are not modelled.",
        "<b>Validation.</b> The model is verified by tests but not validated against field collections, and the screenshots "
        "of the platform show demonstration data.",
        "<b>External figures.</b> Official e-waste estimates differ by method; the per-person figure for the UT is described "
        "by its source as an underestimate; price listings and rate cards are undated web pages.",
    ])


# ======================================================================= CHAPTER 8
def ch8(r):
    r.chapter(8, "Conclusion, Recommendations and Future Scope")
    r.h2("8.1 Conclusions")
    r.p("EcoTrace set out to connect what households say about their old electronics with what a collection system would "
        "have to do to recover them. The answers to the five research questions are as follows.")
    r.p("<b>RQ1.</b> Storage at home is the default. Three in four respondents hold unused devices, about 3.7 per household, "
        "and only one in twenty normally uses an authorised recycler.")
    r.p("<b>RQ2.</b> Concern about personal data is the most common barrier. Convenience, in the form of free doorstep "
        "collection, is the motivator that holds up under scrutiny; cash and promised deletion are weaker than they first "
        "appeared.")
    r.p("<b>RQ3.</b> Most respondents prefer doorstep pickup and few will travel more than 3 km. Willingness to use a free "
        "authorised service is high (86.8%), but the firmly committed core is much smaller (17.1%).")
    r.p("<b>RQ4.</b> Under the stated assumptions, adding doorstep pickup more than doubles collections compared with "
        "drop-off centres alone; two vans are the efficient fleet for 3,000 households at the default conversion; and the "
        "conversion from intention to action is the dominant uncertainty.")
    r.p("<b>RQ5.</b> A survey-driven twin can be linked to a live booking and collection platform: real bookings, van "
        "positions and collections stream into the model, and the platform runs on a small cloud instance with 50 passing "
        "automated tests. One van breaks even at a net margin of about ₹6 to ₹18 per kg depending on load and "
        "conversion; whether recyclers will pay that is not yet known.")
    r.p("The broader conclusion is about method. Joining a behavioural survey to an explicit simulation made it possible "
        "to rank the unknowns. The project now knows which number to measure first, and has built the tool to measure it.")

    r.h2("8.2 Recommendations")
    r.h3("8.2.1 For the next phase of this study")
    r.numbered([
        "Complete the survey to at least 250 responses with quotas by age group and locality, enforce the choice limits on "
        "Q7 and Q11, and separate “prefer doorstep pickup” from the distance scale.",
        "Add questions on willingness to accept a payout, the number and type of devices a household would hand over now, "
        "and trust in data wiping, so that the cash and privacy findings can be tested directly.",
        "Replace the assumptions in {t:assump} with measured values as soon as pilot data exist, starting with the conversion "
        "from stated willingness to booking.",
    ])
    r.h3("8.2.2 For a collection pilot")
    r.numbered([
        "Run a 90-day, one-van pilot in the five PIN codes with the most responses (180001, 180004, 180020, 180006, 180002). "
        "At the modelled daily cost of ₹1,499 for 74 operating days, crew, vehicle depreciation and sundries come to "
        "about ₹1,10,911, before storage, insurance, wiping tools and marketing.",
        "Measure bookings per household reached, kilograms and devices per pickup by type, pickups and kilometres per "
        "van-day, and data-wipe uptake; A/B-test a small payout against a free service.",
        "Obtain written delivered-price quotes from at least three registered recyclers and freight quotes from Jammu before "
        "launch, and obtain legal advice on operating as a collection partner under the 2022 Rules.",
        "Adopt a documented wiping procedure aligned with recognised sanitisation guidance {c:nist80088}, with physical "
        "destruction as an option for devices that cannot be wiped.",
    ])
    r.h3("8.2.3 For the municipality and producers")
    r.numbered([
        "Pair JMC's door-to-door vehicles with a booking and routing layer so that trips follow requests rather than fixed "
        "rounds, and publish a simple data-wiping assurance for citizens.",
        "Use producer EPR obligations to fund collection in a region that has no registered recycler, through partnerships "
        "with producer responsibility organisations that can certify the material.",
    ])

    r.h2("8.3 Future Scope")
    r.bullets([
        "<b>Calibration and validation.</b> Fit the conversion and incentive parameters to pilot bookings and compare the "
        "twin's predicted pickups with observed ones.",
        "<b>Closing the loop.</b> Let the twin propose van assignments and routes that a dispatcher accepts, moving from a "
        "digital shadow towards a full digital twin.",
        "<b>Better routing.</b> Replace the nearest-neighbour heuristic with a vehicle-routing solver with time windows for "
        "booked slots.",
        "<b>Wider model scope.</b> Add costs per scenario, emissions per kilometre and per kilogram recovered, recycler "
        "capacity and the informal sector as a competing channel.",
        "<b>Richer behaviour.</b> Measure TPB constructs with validated multi-item scales and estimate a choice model for "
        "channel and incentive, instead of single-item proxies.",
        "<b>Platform hardening.</b> Add a domain name and end-to-end HTTPS to the origin, a managed database for high "
        "availability, and field-tested GPS from drivers' phones.",
        "<b>Other cities.</b> The pipeline is location-independent: a new survey export and a new set of PIN codes are "
        "enough to build a twin for another city.",
    ])

    r.h2("8.4 Closing Remark")
    r.p("The devices in Jammu's drawers will not reach a recycler on their own. This project shows that the people who own "
        "them are mostly willing, that convenience and trust are what stand in the way, and that a small, measurable pilot "
        "is the right next step. The tools to run and learn from that pilot now exist.")


# ======================================================================= APPENDICES
def appendices(r):
    r.appendix("A", "Questionnaire and Observed Answers")
    r.p("{t:qa} reproduces the 12 questionnaire items with the answer options as they appear in the export and the number "
        "of respondents who chose each (n = 76). For multiple-answer items the counts sum to more than 76.")
    r.table("qa", "Questionnaire items and observed answers", ["No.", "Question", "Type", "Answers observed (count)"], [
        ["1", "What is your age group?", "Single", "Below 18 (2); 18–24 (50); 25–34 (18); 35–44 (4); 45 and above (2)"],
        ["2", "Which electronic products does your household currently own or use?", "Multiple", "Mobile phones (72); Laptops / Computers (64); Chargers / Earphones / Cables (61); Refrigerators / Washing machines (55); Televisions (53); Batteries / Power banks (48); Tablets (48); Other electronic appliances (32)"],
        ["3", "Approximately how many unused, damaged or unwanted electronic products are currently stored in your household?", "Single", "None (14); 1–2 (22); 3–5 (18); 6–10 (12); More than 10 (5); Not sure (5)"],
        ["4", "What do you usually do with old, damaged or unused electronic products?", "Multiple", "Keep them at home (50); Repair and reuse (39); Sell to scrap dealers (15); Give to friends or family (14); Throw away with regular waste (13); Exchange while buying new products (13); Sell to second-hand buyers (10); Donate (5); Give to authorised recyclers (4)"],
        ["5", "What is the biggest reason you do not dispose of or recycle your old electronic products?", "Single", "I am concerned about personal data (23); I may need them in the future (16); No particular reason (14); I do not know where to recycle them (9); They still have resale value (5); Lack of time or convenience (4); I do not trust recycling agencies (3); Collection centres are too far away (2)"],
        ["6", "How familiar are you with e-waste and its environmental impact?", "Single", "Very familiar (22); Somewhat familiar (34); Heard about it but know little (15); Not familiar (5)"],
        ["7", "What would motivate you most to recycle your old electronic products? (Choose up to two)", "Up to 2", "Free doorstep collection (34); Nearby collection centres (23); Instant cash / UPI payment (22); Exchange offers or shopping discounts (21); Secure personal data deletion (18); Environmental protection (16); No particular incentive (11); Recycling certificates or reward points (3)"],
        ["8", "Which e-waste collection method would you prefer?", "Single", "Free doorstep pickup (44); Nearby collection centre (17); Authorised recycling centre (9); College / University collection point (3); Electronic retail shop drop-off (2); Municipal collection point (1)"],
        ["9", "How far would you be willing to travel to dispose of your e-waste?", "Single", "Within 1 km (23); 1–3 km (25); 3–5 km (8); Prefer doorstep pickup (20)"],
        ["10", "Would you use a free, authorised e-waste collection service available in your locality?", "Single", "Definitely yes (32); Probably yes (34); Not sure (7); Probably not (1); Definitely not (2)"],
        ["11", "Which features would you find most useful in an e-waste collection platform? (Choose up to three)", "Up to 3", "Locate nearest collection centre (43); Book doorstep collection (42); Secure data deletion confirmation (24); Track collection and recycling status (21); Estimate the value of old devices (20); Receive instant rewards (14); View environmental impact (10); Download recycling certificate (7)"],
        ["12", "What is your PIN code or locality?", "Text", "Free text; 34 distinct answers, of which 5 are not valid PIN codes"],
    ], widths=[0.35, 2.0, 0.65, 2.9], font=8.8)

    r.appendix("B", "Setup and Reproduction Guide")
    r.p("All commands are run from the project folder that contains <c>poc/</c> and <c>twin/</c>. The server needs only "
        "Python 3; the analysis scripts need SciPy, NumPy and Matplotlib; the tests need Node.js.")
    r.code('''# 1. Clean the survey export and build the dashboard data
python poc/pipeline/build_data.py ewaste.xlsx

# 2. Geocode PIN codes and fetch building footprints (one-off, about 46 MB download)
python twin/pipeline/fetch_buildings.py

# 3. Run the platform locally (no login in local mode; binds to 127.0.0.1)
python twin/server.py            # then open http://127.0.0.1:8765/

# 4. Regenerate the analysis behind this report
python docs/startup/analysis.py                  # survey statistics
node   docs/compute_results.js                   # scenario and sensitivity results
node   docs/startup/ops_metrics.js               # fleet-sizing runs
python docs/startup/economics.py                 # unit economics
python docs/major_project/stats_extra.py         # exploratory tests
python docs/major_project/make_figures.py        # figures
python docs/major_project/build_major_report.py  # this report (.docx)

# 5. Run the automated tests
cd poc  && python -m unittest discover -s tests && node --test tests/sim.test.js
cd twin && node --test tests/engine.test.js && python tests/test_server.py''', "project README files and scripts")
    r.p("{t:pages} lists the pages of the running system.")
    r.table("pages", "Pages of the running system", ["Path", "Users", "Purpose"], [
        ["/", "Public", "Landing page with live impact counters, how it works, privacy promise"],
        ["/book", "Residents", "Three-step booking, live tracking with van ETA, cancel, PDF record"],
        ["/verify", "Anyone", "Check a signed collection-record number"],
        ["/driver", "Drivers", "Stops by distance, GPS sharing, collect with weight and wipe"],
        ["/ops", "Dispatchers, admins", "Overview, bookings with live map, recycler manifests, audit log, CSV export, team"],
        ["/twin/", "Planners, dispatchers", "Live Digital Twin with A | B comparison and sensitivity analysis"],
        ["/poc/", "Planners, researchers", "Survey dashboard and first-version scenario model"],
    ], widths=[0.8, 1.5, 3.6], font=9.5)

    r.appendix("C", "Complete List of Automated Tests")
    r.p("{t:alltests} lists all 50 automated tests by identifier. All passed on 8 December 2026.")
    tests = [
        ("P-01", "Pipeline", "Wilson interval: known value"), ("P-02", "Pipeline", "Wilson interval: bounds and empty input"),
        ("P-03", "Pipeline", "Splitting of multiple-choice answers"), ("P-04", "Pipeline", "Timestamp parsing"),
        ("P-05", "Pipeline", "Swapped serial dates are repaired"), ("P-06", "Pipeline", "Serial dates untouched without month-first text"),
        ("P-07", "Pipeline", "Answer counts sum correctly"), ("P-08", "Pipeline", "Invalid PIN codes are flagged"),
        ("P-09", "Pipeline", "Timestamps are chronological after repair"), ("P-10", "Pipeline", "Shares consistent with counts"),
        ("S-01", "First-version model", "Survey data loaded"), ("S-02", "First-version model", "Answer parsing"),
        ("S-03", "First-version model", "Same seed identical, different seed differs"), ("S-04", "First-version model", "Conservation of stored devices"),
        ("S-05", "First-version model", "Doorstep capacity never exceeded"), ("S-06", "First-version model", "No channels means nothing collected"),
        ("S-07", "First-version model", "Levers move outcomes in the expected direction"), ("S-08", "First-version model", "Nearest-neighbour tour of a unit square is its perimeter"),
        ("E-01", "Twin engine", "Households inherit survey answers"), ("E-02", "Twin engine", "Deterministic for a fixed seed"),
        ("E-03", "Twin engine", "Device conservation and KPI consistency"), ("E-04", "Twin engine", "Decisions only in active hours; pickups only in or near shift"),
        ("E-05", "Twin engine", "More vans give shorter waits (same seed)"), ("E-06", "Twin engine", "No channels: no collection, all demand unmet"),
        ("E-07", "Twin engine", "Adding a centre live unlocks blocked households"), ("E-08", "Twin engine", "Asynchronous router blocks the clock until the route arrives"),
        ("E-09", "Twin engine", "Van position stays on its path and ends at depot"), ("E-10", "Twin engine", "Households are placed on supplied buildings"),
        ("E-11", "Twin engine", "Common random numbers: lever change does not reshuffle unaffected households"),
        ("E-12", "Twin engine", "Real booking injected, served first, reported"), ("E-13", "Twin engine", "Driver claim removes a real booking from the simulated queue; confirmation collects it"),
        ("E-14", "Twin engine", "Van trails follow the route geometry"), ("E-15", "Twin engine", "Sensitivity analysis runs and reports a bootstrap spread"),
        ("V-01", "Server", "Static allow-list and security headers"), ("V-02", "Server", "ETag and gzip"),
        ("V-03", "Server", "Login, roles and sessions"), ("V-04", "Server", "Keep-alive connection never leaks identity"),
        ("V-05", "Server", "Forged cookie rejected"), ("V-06", "Server", "Passwords are hashed"),
        ("V-07", "Server", "Team management"), ("V-08", "Server", "Input validation"),
        ("V-09", "Server", "Full lifecycle, certificate and verification"), ("V-10", "Server", "CSV formula injection neutralised"),
        ("V-11", "Server", "Resident cancel and state rules"), ("V-12", "Server", "Twin update compatibility"),
        ("V-13", "Server", "Booking rate limit (sixth booking returns 429)"), ("V-14", "Server", "Login rate limit"),
        ("V-15", "Server", "Origin secret header"), ("V-16", "Server", "Health check and reset are admin-only"),
        ("V-17", "Server", "Version 0.3 database upgrades in place"),
    ]
    r.table("alltests", "All automated tests", ["ID", "Suite", "Test", "Result"],
            [[a, b, c, "Pass"] for a, b, c in tests], widths=[0.55, 1.35, 3.4, 0.6], font=9)

    r.appendix("D", "Supplementary Tables")
    r.p("{t:famwill} and {t:agewill} give the full cross-tabulations behind the first and fourth rows of {t:assoc}.")
    r.table("famwill", "Familiarity (Q6) by willingness (Q10), respondent counts",
            ["Familiarity", "Definitely yes", "Probably yes", "Not sure", "Probably not", "Definitely not", "Total"], [
                ["Very familiar", "11", "6", "3", "1", "1", "22"],
                ["Somewhat familiar", "14", "19", "1", "0", "0", "34"],
                ["Heard about it but know little", "6", "6", "3", "0", "0", "15"],
                ["Not familiar", "1", "3", "0", "0", "1", "5"],
                ["Total", "32", "34", "7", "1", "2", "76"],
            ], widths=[2.0, 0.75, 0.75, 0.65, 0.7, 0.75, 0.5], font=9, align="lrrrrrr")
    r.table("agewill", "Age group (Q1) by willingness (Q10), respondent counts",
            ["Age group", "Definitely yes", "Probably yes", "Not sure", "Probably not", "Definitely not", "Total"], [
                ["Below 18", "0", "2", "0", "0", "0", "2"],
                ["18–24", "23", "20", "6", "0", "1", "50"],
                ["25–34", "5", "10", "1", "1", "1", "18"],
                ["35–44", "3", "1", "0", "0", "0", "4"],
                ["45 and above", "1", "1", "0", "0", "0", "2"],
                ["Total", "32", "34", "7", "1", "2", "76"],
            ], widths=[2.0, 0.75, 0.75, 0.65, 0.7, 0.75, 0.5], font=9, align="lrrrrrr")
    r.p("{t:anchors} lists the PIN codes that form the simulation area and {t:excluded} those left out of the map; "
        "respondents in excluded PIN codes still contribute their answers to the behavioural model.")
    r.table("anchors", "PIN-code anchors of the Digital Twin (weight = survey responses)", ["PIN", "Place", "Weight", "Latitude", "Longitude"], [
        ["180001", "Jammu", "21", "32.7254", "74.8626"], ["180004", "Jammu", "7", "32.7030", "74.8610"],
        ["180020", "Jammu", "4", "32.6916", "74.8790"], ["180006", "Jammu", "4", "32.7170", "74.8677"],
        ["180002", "Jammu", "4", "32.7328", "74.8403"], ["182101", "Udhampur", "3", "32.9253", "75.1352"],
        ["180011", "Jammu", "2", "32.6774", "74.9015"], ["181132", "Jammu", "2", "32.6382", "74.8582"],
        ["180003", "Jammu", "2", "32.6952", "74.8500"], ["180005", "Jammu", "2", "32.7425", "74.8572"],
        ["180015", "Jammu", "1", "32.6909", "74.8982"], ["181101", "Jammu", "1", "32.7137", "74.8293"],
        ["181133", "Samba", "1", "32.6364", "74.9185"], ["180007", "Jammu", "1", "32.7655", "74.8499"],
        ["180013", "Jammu", "1", "32.7724", "74.8359"], ["181221", "Jammu", "1", "32.8103", "74.9132"],
        ["180010", "Jammu", "1", "32.6697", "74.8779"], ["Total", "17 PIN codes", "58", "", ""],
    ], widths=[0.9, 1.4, 0.8, 1.1, 1.1], font=9.3, align="llrrr")
    r.table("excluded", "PIN-code answers excluded from the map", ["Answer", "Reason"], [
        ["182121, 1335, 18002, 18004, 18003, Janipur", "Not found by the geocoder"],
        ["182143 (60 km), 182222 (85 km), 182203 (100 km), 190019 (142 km)", "More than 40 km from the main cluster (J&K)"],
        ["134114 (289 km), 249401 (435 km), 250002 (493 km), 110051 (504 km)", "Outside J&K"],
        ["302004 (651 km), 303007 (655 km), 305004 (690 km)", "Outside J&K"],
    ], widths=[3.9, 2.0], font=9.3)
    r.table("costin", "Inputs of the unit-economics model", ["Input", "Value", "Status", "Note"], [
        ["Driver wage", "₹400/day", "Cited {c:jk_wages2022}", "Semi-skilled minimum wage, 2022 notification"],
        ["Helper wage", "₹311/day", "Cited {c:jk_wages2022}", "Unskilled minimum wage, 2022 notification"],
        ["Wage multiplier", "1.5", "Assumed", "Retention premium; also covers a reported later revision whose rates we could not verify"],
        ["Vehicle price", "₹3,48,448", "Cited {c:drivespark}", "Electric cargo three-wheeler, ex-showroom listing (indicative)"],
        ["Vehicle life", "1,500 days", "Assumed", "5 years × 300 days, straight line, no resale, no financing"],
        ["Vehicle running", "₹150/day", "Assumed", "Insurance, maintenance, parking, permits"],
        ["Energy", "₹1/km", "Assumed", "Electricity per km"],
        ["Phone and sundries", "₹50/day", "Assumed", "Data, packing material"],
        ["Aggregation and freight", "₹4/kg", "Assumed", "Jammu to a registered recycler outside the UT"],
    ], widths=[1.3, 0.9, 1.1, 2.6], font=9.3)
