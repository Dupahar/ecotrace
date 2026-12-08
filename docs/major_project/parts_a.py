"""Chapters 1 to 3: Introduction, Literature Review, Research Methodology and Requirements."""


def build(r):
    ch1(r)
    ch2(r)
    ch3(r)


# ======================================================================= CHAPTER 1
def ch1(r):
    r.chapter(1, "Introduction")
    r.h2("1.1 Background")
    r.p("Electrical and electronic equipment now reaches almost every household, and every device eventually stops being "
        "useful to its owner. What happens next decides whether the copper, gold, plastics and rare metals inside it are "
        "recovered, or whether lead, mercury and brominated compounds leak into soil and air through crude dismantling "
        "{c:widmer2005,robinson2009}. Electronic waste (e-waste) is therefore both a pollution problem and a resource problem.")
    r.p("The global numbers have grown steadily. The Global E-waste Monitor 2024 reports that the world generated a record "
        "62 million tonnes of e-waste in 2022, that only 22.3% of it was documented as properly collected and recycled, and "
        "that generation could reach 82 million tonnes by 2030 {c:gem2024}. India follows the same direction. Estimates "
        "submitted by the Central Pollution Control Board (CPCB) to the National Green Tribunal, built from producers' sales "
        "recorded on the Extended Producer Responsibility (EPR) portal, show e-waste generation rising from 11.49 lakh tonnes "
        "in 2023–24 to 13.63 lakh tonnes in 2024–25, with a projection of 31.66 lakh tonnes for 2029–30 "
        "{c:cpcb_ngt2025}. {f:india} plots these three figures.")
    r.fig("india", "f1_india_ewaste.png", "E-waste generation in India from CPCB estimates, in lakh tonnes; the 2029–30 "
          "value is a projection (data: {c:cpcb_ngt2025})", 4.8)
    r.p("A large part of the problem sits inside homes. Phones that still switch on, laptops with a cracked hinge, chargers "
        "and dead power banks collect in drawers because the owner is unsure what to do with them. Studies in several "
        "countries describe this hoarding stage as a bottleneck of the reverse supply chain: collection systems cannot recover "
        "what households do not release {c:ylamella2015,saphores2006}.")

    r.h2("1.2 The Situation in Jammu")
    r.p("This project is set in Jammu, the winter capital of the Union Territory (UT) of Jammu and Kashmir. Three public "
        "facts describe the formal e-waste chain in the region. First, CPCB's district-wise table, as on 31 October 2025, "
        "lists Jammu and Kashmir with no registered e-waste recycler {c:cpcb_ngt2025}. Second, the Jammu & Kashmir Pollution "
        "Control Committee told the Tribunal that there is only one authorised dismantler in the UT and estimated UT e-waste "
        "generation for 2019–20 at 13,602.56 tonnes, about 0.90 kg per person, an estimate that it describes as leaving "
        "out some product categories {c:jkpcc2024}. Third, the Jammu Municipal Corporation (JMC) accepts e-waste at its "
        "Reduce-Reuse-Recycle (RRR) centres and asks citizens to make sure their personal data is deleted or backed up before "
        "hand-over {c:jmc_rrr}; in April 2026 it also flagged off ten door-to-door e-waste vehicles funded through corporate "
        "social responsibility {c:jmc_vehicles2026}.")
    r.p("Put together, these facts describe a city where municipal collection is new, where material has to travel outside "
        "the UT to reach a registered recycler, and where the responsibility for data on old devices is left with the owner. "
        "That is the setting in which EcoTrace was designed.")

    r.h2("1.3 Motivation")
    r.p("Most e-waste studies in India look either at consumers or at logistics. Consumer studies measure awareness and "
        "willingness but rarely ask what those answers would mean for the number of vans, the waiting time or the cost of a "
        "collection service. Logistics studies optimise networks but usually take the flow of returned products as given. "
        "Our team includes students of business administration and of engineering, and we saw an opportunity to connect the "
        "two halves: the management students would find out why households keep their devices and what would change their "
        "minds, and the engineering students would turn those answers into a working model and a working service.")
    r.p("A second motivation was practical. Jammu has few formal options, and the survey itself showed that only a handful "
        "of respondents had ever handed a device to an authorised recycler. A tool that lets a planner test, before spending "
        "money, whether doorstep pickup, more drop-off centres or a cash incentive would bring out more devices could be "
        "useful to the municipality, to producers who carry EPR obligations, and to any start-up that wants to work in this "
        "space.")

    r.h2("1.4 Problem Statement")
    r.p("Households in Jammu hold unused electronic devices that do not reach formal recycling. On the consumer side, "
        "concern about personal data, uncertainty about the residual value of devices and a lack of convenient options "
        "discourage disposal. On the operational side, distance to collection points, waiting time and the absence of a "
        "registered recycler in the UT make collection costly. There is no tool that links what households say about these "
        "barriers to the operational outcomes of a collection system. This project asks how consumer behaviour and "
        "reverse-logistics design jointly determine how much household e-waste can be collected, and builds a "
        "survey-driven Digital Twin to answer that question for Jammu.")

    r.h2("1.5 Objectives")
    r.p("The objectives were fixed in the project synopsis and are restated here in the form used to evaluate the work in "
        "Chapter 7.")
    r.numbered([
        "To examine consumer attitudes, perceptions and behavioural barriers towards e-waste disposal and recycling.",
        "To understand how data-privacy concerns, perceived residual value and financial incentives influence participation.",
        "To analyse preferences for collection channels, travel distance and convenience.",
        "To identify logistical constraints that affect the efficiency of a reverse-logistics network.",
        "To analyse the relationship between consumer behaviour and operational performance in e-waste collection.",
        "To explore digital-twin technology for simulating and improving e-waste collection networks.",
        "To develop an interactive dashboard for evaluating collection and incentive scenarios.",
    ])

    r.h2("1.6 Research Questions")
    r.p("The objectives lead to five research questions (RQ). RQ1 to RQ3 are answered mainly by the survey, RQ4 and RQ5 by "
        "the model and the prototype.")
    r.table("rq", "Research questions and where they are answered", ["RQ", "Question", "Answered in"], [
        ["RQ1", "How do Jammu households currently deal with unused electronic devices, and how many do they store?", "Sections 7.1, 7.5"],
        ["RQ2", "Which barriers keep devices at home, and which motivators and features would make households act?", "Sections 7.2, 7.3"],
        ["RQ3", "Which collection channel and travel distance do households prefer, and how willing are they to use a free authorised service?", "Sections 7.4, 7.6"],
        ["RQ4", "Under stated assumptions, how do channel design, incentives and fleet size change devices collected, waiting time and van use?", "Sections 6.6–6.8, 7.7"],
        ["RQ5", "Can a survey-driven digital twin be linked to a live booking and collection system, and what would one pickup van need to break even?", "Chapters 5, 6; Section 7.8"],
    ], widths=[0.6, 3.9, 1.3])

    r.h2("1.7 Scope and Delimitations")
    r.p("The geographic scope is the Jammu urban area and nearby localities, defined by the PIN codes that respondents "
        "reported. Seventeen PIN codes, which account for 58 of the 76 responses, lie within 40 km of the main cluster and "
        "form the simulation area; respondents from other places still contribute their answers to the behavioural model. "
        "The survey ran from 25 November to 7 December 2026. The study covers household (not business or institutional) "
        "e-waste, and it measures stated intentions, not observed disposal. The simulation compares scenarios under "
        "explicit assumptions and is not a forecast. The cost model covers one pickup van and stops at the gate of a "
        "registered recycler; recycling processes, emissions and the informal sector are outside the model.")

    r.h2("1.8 Contributions")
    r.bullets([
        "A cleaned, documented survey dataset of 76 responses with traceable data-quality repairs, and a descriptive and "
        "exploratory statistical analysis of disposal behaviour in Jammu.",
        "An agent-based Digital Twin in which each household copies a real respondent and sits on a real building footprint, "
        "with scenario comparison under common random numbers, one-at-a-time sensitivity analysis and a survey bootstrap.",
        "A working collection platform (booking, tracking, driver app, operations console, signed collection records and "
        "recycler hand-over) that feeds live events into the twin, deployed on Amazon Web Services with automated tests.",
        "A transparent unit-economics model that states the break-even margin per kilogram instead of assuming an unverified "
        "recycler price.",
    ])

    r.h2("1.9 Organisation of the Report")
    r.p("Chapter 2 reviews the literature on e-waste, consumer behaviour, reverse logistics and digital twins, and identifies "
        "the gap this project addresses. Chapter 3 describes the survey design, the sample, the statistical methods and the "
        "system requirements. Chapter 4 presents the design of the data pipeline, the simulation model and the operating "
        "platform. Chapter 5 explains the implementation with code excerpts and screenshots. Chapter 6 reports testing, "
        "verification and sensitivity analysis. Chapter 7 presents and discusses the survey findings, simulation results "
        "and economics. Chapter 8 concludes with recommendations and future work. The appendices contain the questionnaire "
        "with observed answers, a setup guide, the full list of automated tests and supporting tables.")


# ======================================================================= CHAPTER 2
def ch2(r):
    r.chapter(2, "Literature Review")
    r.p("This chapter reviews four bodies of work that meet in EcoTrace: e-waste as a waste stream and its regulation in "
        "India, the behaviour of households towards their old devices, reverse logistics, and digital twins with the "
        "simulation methods behind them. It closes with a comparison of the reviewed studies, the research gap and the "
        "conceptual framework used in the rest of the report.")

    r.h2("2.1 E-Waste as an Environmental and Economic Problem")
    r.p("Widmer and co-authors described e-waste as one of the fastest growing waste streams and showed that definitions, "
        "volumes and management systems differed widely between countries {c:widmer2005}. Robinson assessed global production "
        "and the environmental impacts of informal processing, drawing attention to the release of heavy metals and "
        "persistent organic pollutants where devices are burnt or leached in the open {c:robinson2009}. Both reviews make the "
        "same practical point: how a device is collected decides how it is treated. A device that reaches a registered "
        "recycler can be processed under controls; a device that stays at home, goes into the municipal bin or is sold to an "
        "unregulated dismantler cannot.")
    r.p("The Global E-waste Monitor 2024 quantifies the gap between generation and formal recycling at the global level: "
        "22.3% of the 62 million tonnes generated in 2022 was documented as collected and recycled in an environmentally "
        "sound way {c:gem2024}. The remaining material was not necessarily dumped; much of it was stored, traded or processed "
        "informally, which is exactly the part of the system that household behaviour controls.")

    r.h2("2.2 Regulatory Setting in India")
    r.p("India's E-Waste (Management) Rules, 2022 came into force on 1 April 2023. They make producers responsible for "
        "meeting annual recycling targets, expressed as a share of the weight of equipment they placed on the market in an "
        "earlier year, and they restrict registration on the CPCB portal to manufacturers, producers, refurbishers and "
        "recyclers {c:ewr2022}. Producers may use third parties such as producer responsibility organisations, collection "
        "centres and dealers, but the obligation stays with the producer. {t:epr} lists the targets in Schedule III.")
    r.table("epr", "EPR recycling targets for producers under the E-Waste (Management) Rules, 2022, Schedule III {c:ewr2022}",
            ["Year", "2023–24", "2024–25", "2025–26", "2026–27", "2027–28", "2028–29 onward"],
            [["Target (% by weight)", "60%", "60%", "70%", "70%", "80%", "80%"]],
            widths=[1.5, 0.7, 0.7, 0.7, 0.7, 0.7, 0.95], align="lcccccc")
    r.p("A 2024 amendment introduced a price band for EPR certificates, with a ceiling and a floor set as shares of the "
        "environmental compensation rate {c:ewr2024}. CPCB's guidelines then published the resulting prices per kilogram for "
        "each product category {c:cpcb_ec2024}. {t:eprprice} shows the four categories that cover most household devices. "
        "The floor price matters for this project because it sets a minimum value on every kilogram that a registered "
        "recycler certifies, and therefore indirectly on what a recycler can pay a collector.")
    r.table("eprprice", "EPR certificate price band for selected categories, in ₹ per kg {c:cpcb_ec2024}",
            ["Category", "Ceiling", "Floor"],
            [["IT and telecommunication equipment (including smartphones, laptops)", "112", "34"],
             ["Consumer electrical and electronics and PV panels", "74", "22"],
             ["Large and small electrical and electronic equipment", "76", "23"],
             ["Electrical and electronic tools", "82", "25"]],
            widths=[4.2, 0.8, 0.8], align="lrr")
    r.p("Data on devices is a separate legal concern. The Digital Personal Data Protection Act, 2023 places duties on "
        "organisations that process personal data {c:dpdp2023}. A collection service that receives phones and laptops will "
        "hold storage media that may contain such data, so a documented wiping or destruction process is part of the service, "
        "not an optional extra. Recognised guidance such as NIST Special Publication 800-88 describes clear, purge and destroy "
        "levels of media sanitisation {c:nist80088}.")

    r.h2("2.3 Consumer Behaviour Towards E-Waste")
    r.h3("2.3.1 Theory of planned behaviour")
    r.p("Ajzen's theory of planned behaviour (TPB) explains an action through the intention to perform it, and explains "
        "intention through three antecedents: attitude towards the behaviour, subjective norms and perceived behavioural "
        "control {c:ajzen1991}. Perceived control is especially relevant to e-waste. A household may approve of recycling and "
        "still keep its devices because it does not know where to go, cannot spare the time, or does not trust that its data "
        "will be safe. Our questionnaire does not measure the TPB constructs with multi-item scales, but its items map onto "
        "them: familiarity relates to knowledge and attitude, the barrier question captures obstacles to perceived control, "
        "and the willingness question is a single-item measure of intention.")
    r.h3("2.3.2 Empirical studies of willingness to recycle")
    r.p("Saphores and co-authors analysed a mail survey of California households and found that willingness to recycle "
        "e-waste was associated with convenience, environmental beliefs and demographic factors such as gender and education "
        "{c:saphores2006}. Wang and colleagues surveyed residents of Beijing and used a logistic regression model to identify "
        "four groups of determinants of willingness and behaviour: the convenience of recycling facilities and services, "
        "residential conditions, recycling habits and economic benefits {c:wang2011}. In India, Dwivedy and Mittal studied "
        "the willingness of residents to take part in e-waste recycling and the factors associated with it {c:dwivedy2013}. "
        "Kumar applied an extended TPB model to young adults' e-waste recycling behaviour in a cross-cultural study, which is "
        "relevant because our sample is dominated by respondents aged 18 to 24 {c:kumar2019}.")
    r.p("Ylä-Mella, Keiski and Pongrácz examined Finnish consumers' views on recycling and re-use of mobile phones and "
        "reported that awareness of recycling did not translate into returning old phones, many of which were kept at home "
        "{c:ylamella2015}. The same storage behaviour appears in our data. Across these studies convenience recurs as a "
        "determinant, while the effect of money is less consistent; this pattern frames how we interpret our own motivator "
        "questions in Chapter 7.")
    r.h3("2.3.3 Data privacy as a barrier")
    r.p("Phones and laptops store photographs, messages, banking applications and passwords. Owners who cannot verify that "
        "this data has been removed have a reason to keep the device, whatever their environmental attitude. JMC's own notice "
        "leaves data deletion to the citizen {c:jmc_rrr}. Formal sanitisation methods exist {c:nist80088}, but a household "
        "rarely sees evidence that they were applied. This is why EcoTrace records the wiping method and time against each "
        "collection and issues a verifiable record.")

    r.h2("2.4 Reverse Logistics")
    r.p("Rogers and Tibben-Lembke defined reverse logistics as the process of moving goods from their final destination "
        "for the purpose of capturing value or ensuring proper disposal {c:rogers1999}. Fleischmann and co-authors reviewed "
        "quantitative models for reverse logistics and grouped them into distribution planning, inventory control and "
        "production planning; they stressed that the timing, quantity and quality of returns are far more uncertain than in "
        "forward supply chains {c:fleischmann1997}. Govindan, Soleimani and Kannan reviewed several hundred papers on reverse "
        "logistics and closed-loop supply chains and noted that many network-design models still treat return volumes as "
        "fixed inputs {c:govindan2015}.")
    r.p("For household e-waste the uncertainty is mostly behavioural: the number of devices that come out of homes depends "
        "on whether people decide to release them, and that decision depends on the channel offered. A collection network "
        "model that ignores this link will mis-size the fleet. This is the point at which the survey and the simulation in "
        "EcoTrace are joined.")

    r.h2("2.5 Digital Twins")
    r.p("Grieves and Vickers described the digital twin as a virtual representation of a physical product or system, linked "
        "to it by data flows, that can be used to predict and study behaviour that would be costly or unsafe to test in the "
        "real world {c:grieves2017}. Kritzinger and co-authors drew a useful distinction based on the direction of automatic "
        "data flow: a digital model has no automatic link to the physical object, a digital shadow receives data "
        "automatically from the physical object, and a full digital twin exchanges data automatically in both directions "
        "{c:kritzinger2018}. Tao and colleagues surveyed industrial applications and identified modelling, data fusion and "
        "interaction between the physical and virtual sides as the main research questions {c:tao2019}.")
    r.p("By these definitions the EcoTrace twin is a digital model when it runs on survey-driven synthetic demand, and moves "
        "towards a digital shadow when real bookings and van positions stream into it from the operating platform. It does "
        "not yet send decisions back to the physical system automatically; dispatchers act on what they see. We return to "
        "this classification in Chapter 7.")

    r.h2("2.6 Simulation Methods")
    r.p("Agent-based modelling represents a system as a set of autonomous agents whose individual rules produce collective "
        "behaviour. Bonabeau argued that it suits human systems with heterogeneous agents and local interactions "
        "{c:bonabeau2002}, and Macal and North gave a practical tutorial on its structure and uses {c:macal2010}. Household "
        "e-waste fits this view: each household has its own stock, preferences and patience, and the outcome emerges from "
        "many small decisions meeting a limited fleet.")
    r.p("The operational side of the model is a discrete-event simulation in which time jumps from one event to the next "
        "(a decision, an arrival at a centre, a pickup, the end of a trip). Law describes the methods used here for "
        "variance reduction and output analysis, in particular common random numbers for comparing alternatives and "
        "replications for estimating output spread {c:law2015}. Saltelli and co-authors set out the logic of sensitivity "
        "analysis, of which our one-at-a-time tornado analysis is the simplest form {c:saltelli2008}.")

    r.h2("2.7 Summary of Reviewed Studies")
    r.p("{t:litsum} compares the main studies by context, method and the point most relevant to this project.")
    r.table("litsum", "Comparison of reviewed studies", ["Study", "Context", "Method", "Point used in EcoTrace"], [
        ["Ajzen (1991) {c:ajzen1991}", "General theory", "Theory of planned behaviour", "Intention and perceived control frame the survey constructs"],
        ["Saphores et al. (2006) {c:saphores2006}", "California households", "Mail survey, multivariate models", "Convenience and beliefs relate to willingness"],
        ["Wang et al. (2011) {c:wang2011}", "Beijing residents", "Questionnaire, logistic regression", "Convenience, habits and economic benefit as determinants"],
        ["Dwivedy and Mittal (2013) {c:dwivedy2013}", "Indian residents", "Survey", "Willingness to participate in India"],
        ["Kumar (2019) {c:kumar2019}", "Young adults, cross-cultural", "Extended TPB", "Behaviour of the age group that dominates our sample"],
        ["Ylä-Mella et al. (2015) {c:ylamella2015}", "Finnish consumers, mobile phones", "Survey", "Awareness does not ensure return; storage at home"],
        ["Fleischmann et al. (1997) {c:fleischmann1997}", "Reverse logistics", "Review of quantitative models", "Uncertain timing and quantity of returns"],
        ["Govindan et al. (2015) {c:govindan2015}", "Reverse logistics and closed loops", "Literature review", "Return volumes often treated as fixed inputs"],
        ["Kritzinger et al. (2018) {c:kritzinger2018}", "Manufacturing", "Categorical review", "Model, shadow and twin distinguished by data flow"],
        ["Macal and North (2010) {c:macal2010}", "Simulation", "Tutorial", "Structure of agent-based models"],
    ], widths=[1.7, 1.25, 1.35, 1.9], font=9.5)

    r.h2("2.8 Research Gap")
    r.p("The reviewed consumer studies measure willingness and its determinants, but stop before the operational "
        "consequences: none of them asks how many vans or centres a stated preference implies. The reviewed logistics "
        "studies model networks but take return flows as given. Digital-twin work concentrates on manufacturing assets, not "
        "on behaviour-driven service systems. We found no published work for Jammu that combines primary data on household "
        "e-waste behaviour with a simulation of collection on real geography and a working collection service. EcoTrace "
        "addresses this gap at the scale of a student project: a modest survey, an explicit and testable model, and a "
        "prototype that can collect the field data the model still lacks.")

    r.h2("2.9 Conceptual Framework")
    r.p("{f:framework} shows how the survey constructs feed the model. Stated willingness sets a base probability of "
        "acting. A scenario that removes a household's main barrier or offers one of its chosen motivators raises that "
        "probability by an assumed lift. Channel and distance preferences decide whether the household can be served by "
        "doorstep pickup, a drop-off centre or neither. The model then produces the outcomes a planner cares about: devices "
        "collected, participation, waiting time and van use.")
    r.fig("framework", "f2_framework.png", "Conceptual framework linking survey constructs to model parameters and outcomes", 6.0)


# ======================================================================= CHAPTER 3
def ch3(r):
    r.chapter(3, "Research Methodology and Requirements")
    r.h2("3.1 Research Design")
    r.p("The study combines three designs. The behavioural part is a descriptive, cross-sectional survey with exploratory "
        "tests of association. The operational part is a simulation study in which survey answers drive an agent-based model "
        "of collection. The technology part follows a build-and-evaluate approach: a prototype system is designed, "
        "implemented and tested against stated requirements. {f:design} shows the sequence and which team led each step. The "
        "loop from the scenario step back to the parameters reflects how the work actually ran: each time new responses "
        "arrived, the pipeline, the analysis and the model were regenerated.")
    r.fig("design", "f3_research_design.png", "Research design and division of work between the BBA and B.Tech teams", 6.2)

    r.h2("3.2 Questionnaire Design")
    r.p("The BBA team designed a 12-item online questionnaire in Google Forms. Items were kept short and closed so that the "
        "form could be answered on a phone in about three minutes. {t:items} lists each item with the construct it measures "
        "and how it is used later. The full wording and the observed answer counts are given in Appendix A.")
    r.table("items", "Questionnaire items, constructs and their use", ["No.", "Item (short form)", "Type", "Construct", "Used for"], [
        ["Q1", "Age group", "Single", "Profile", "Sample description, tests"],
        ["Q2", "Electronics owned or used", "Multiple", "Device mix", "Device types and weights in model"],
        ["Q3", "Unused devices stored at home", "Single (bands)", "Stock", "Devices per simulated household"],
        ["Q4", "What you usually do with old devices", "Multiple", "Current behaviour", "Baseline channels"],
        ["Q5", "Biggest reason for not disposing", "Single", "Barrier (perceived control)", "Barrier lift rule"],
        ["Q6", "Familiarity with e-waste impact", "Single", "Knowledge / attitude", "Segment analysis"],
        ["Q7", "Motivators (up to two)", "Multiple", "Incentive response", "Motivator lift rule"],
        ["Q8", "Preferred collection method", "Single", "Channel preference", "Channel choice"],
        ["Q9", "Distance willing to travel", "Single", "Convenience", "Maximum travel km"],
        ["Q10", "Would use a free authorised service", "Single (5-point)", "Intention", "Base probability of acting"],
        ["Q11", "Most useful platform features (up to three)", "Multiple", "Service design", "Product requirements"],
        ["Q12", "PIN code or locality", "Text", "Location", "Geocoding, service area"],
    ], widths=[0.45, 2.0, 1.0, 1.3, 1.6], font=9.5)
    r.p("Two design weaknesses were found only after data collection began. The form did not enforce the “choose up "
        "to” limits on Q7 and Q11, and Q9 mixed a distance scale with the option “Prefer doorstep pickup”. "
        "Both are handled in the analysis (Section 3.5) and are listed as corrections for the next survey round.")

    r.h2("3.3 Sampling and Data Collection")
    r.p("The link was shared through the team's personal, college and neighbourhood networks, which makes this a "
        "convenience sample {c:etikan2016}. It is fast and cheap but over-represents young, connected people, and its results "
        "cannot be generalised to all Jammu households without care. The form received 76 valid responses between "
        "25 November 2026 and 7 December 2026, shown by day in {f:responses}. No response was removed.")
    r.fig("responses", "f3_responses.png", "Responses per day and cumulative total against the target of 250", 5.6)
    r.p("The synopsis set a target of at least 250 responses. The reason is the precision of a proportion. For a simple "
        "random sample, the half-width of a 95% interval for a proportion p is approximately given by {e:moe} "
        "{c:cochran1977}.")
    r.eq("moe", "<i>e</i> = <i>z</i> √( <i>p</i> (1 − <i>p</i>) / <i>n</i> ),   <i>z</i> = 1.96")
    r.p("At the worst case p = 0.5, n = 76 gives e = 1.96 × √(0.25 / 76) = 1.96 × 0.0574 = 0.112, that is "
        "±11.2 percentage points. At n = 250 the half-width falls to 1.96 × √(0.25 / 250) = 0.062, or "
        "±6.2 points, and a ±5-point target would need n = 1.96² × 0.25 / 0.05² ≈ 385. The "
        "current sample is 30.4% of the target (76 / 250). Every proportion in this report is therefore shown with its "
        "interval, and differences between subgroups are treated as indicative.")

    r.h2("3.4 Respondent Profile")
    r.p("The sample is young: 50 respondents (65.8%) are aged 18 to 24 and 18 (23.7%) are aged 25 to 34 ({f:age}). Only "
        "eight respondents are outside these two groups. This matches the way the link was distributed and is the main "
        "reason the results describe young, digitally active households rather than the city as a whole.")
    r.fig("age", "f3_age.png", "Age profile of respondents (n = 76)", 4.6)
    r.p("PIN codes were geocoded with OpenStreetMap's Nominatim service {c:osm}. Fifty-four respondents (71.1%) gave a PIN "
        "code in Jammu district and 63 (82.9%) a PIN code in Jammu and Kashmir ({f:geo}). Six answers could not be geocoded, "
        "five of them because they were not valid six-digit PIN codes. The five most frequent PIN codes were 180001 (21 "
        "responses), 180004 (7), 180020 (4), 180006 (4) and 180002 (4).")
    r.fig("geo", "f3_geography.png", "Respondents by district or state of their PIN code", 5.4)
    r.p("Device ownership is broad ({t:owned}). Nearly every respondent uses a mobile phone, and more than seven in ten "
        "households own a refrigerator or washing machine, which matters for the weight of material a van would carry.")
    r.table("owned", "Electronics owned or used by respondents' households (Q2, multiple answers, n = 76)",
            ["Device type", "Count", "Share", "Wilson 95% CI"], [
                ["Mobile phones", "72", "94.7%", "87.2–97.9%"],
                ["Laptops / computers", "64", "84.2%", "74.4–90.7%"],
                ["Chargers / earphones / cables", "61", "80.3%", "70.0–87.7%"],
                ["Refrigerators / washing machines", "55", "72.4%", "61.4–81.2%"],
                ["Televisions", "53", "69.7%", "58.7–78.9%"],
                ["Batteries / power banks", "48", "63.2%", "51.9–73.1%"],
                ["Tablets", "48", "63.2%", "51.9–73.1%"],
                ["Other electronic appliances", "32", "42.1%", "31.6–53.3%"],
            ], widths=[2.6, 0.8, 0.9, 1.5], align="lrrr")

    r.h2("3.5 Data Preparation")
    r.p("The Google Forms export was processed by a script (<c>poc/pipeline/build_data.py</c>) rather than by hand, so that "
        "every figure can be regenerated when new responses arrive. The script maps each question to a field, splits "
        "multiple-choice answers, cleans PIN codes and records every quality issue it finds. {t:quality} summarises the "
        "issues and how each was treated.")
    r.table("quality", "Data-quality issues and their treatment", ["Issue", "Extent", "Treatment"], [
        ["Day and month swapped in timestamps by a spreadsheet locale (for example 1 December stored as 12 January)",
         "42 of 76 timestamps", "Repaired by rule and logged per row; after repair all responses fall between 25 Nov and 7 Dec 2026 in submission order"],
        ["More options ticked than allowed on Q7 (two) or Q11 (three)", "19 respondents; 25 flags (14 on Q7, 11 on Q11)",
         "Answers kept; a robustness check excluding these 19 respondents is reported (Section 7.3)"],
        ["Invalid PIN codes ('1335', '18002', '18004', '18003', 'Janipur')", "5 respondents",
         "Kept for all questions except geography"],
        ["Banded stock answer (Q3) needs a number", "71 usable answers; 5 'Not sure'",
         "Band midpoints 0, 1.5, 4, 8 and 12 (top band assumed); 'Not sure' excluded from the mean"],
    ], widths=[2.4, 1.4, 2.1], font=9.5)
    r.p("The timestamp repair deserves a note because it would otherwise have corrupted the timeline in {f:responses}. "
        "Dates with a day of 12 or less had been converted to spreadsheet serial numbers with day and month swapped, while "
        "later dates stayed as month-first text. The script repairs only when this exact pattern is present and records the "
        "raw value, the value as read and the repaired value for each of the 42 rows.")

    r.h2("3.6 Methods of Analysis")
    r.h3("3.6.1 Descriptive statistics with interval estimates")
    r.p("Each share is reported with a Wilson score interval {c:wilson1927}, which behaves better than the simple normal "
        "interval when samples are small or shares are near 0 or 1. For k respondents out of n, with p = k / n and "
        "z = 1.96, the interval is given by {e:wilson}.")
    r.eq("wilson", "( p + z²/2n ± z √( p(1 − p)/n + z²/4n² ) ) / ( 1 + z²/n )")
    r.p("The mean number of stored devices is computed from band midpoints and its uncertainty from 5,000 bootstrap "
        "resamples of respondents with a fixed seed {c:efron1979}. The bootstrap makes no assumption about the shape of the "
        "distribution, which is skewed here.")
    r.h3("3.6.2 Exploratory tests of association")
    r.p("To look for relationships that the BBA analysis had proposed (for example, that people worried about data would "
        "be drawn by secure deletion), we built 2 × 2 tables and applied Fisher's exact test {c:fisher1922}, which is "
        "valid when expected cell counts are small. For reference we also report Pearson's chi-square statistic and "
        "Cramér's V as a measure of strength {c:cramer1946}, defined in {e:cramer} for a table with N observations and "
        "smaller dimension k.")
    r.eq("cramer", "<i>V</i> = √( χ² / ( <i>N</i> (<i>k</i> − 1) ) )")
    r.p("Ordinal pairs (familiarity and willingness, stored stock and willingness) were checked with Spearman's rank "
        "correlation, and the headline willingness share was compared with 50% using an exact one-sided binomial test. The "
        "significance level is 0.05. With n = 76 the tests have low power, so a non-significant result means “no "
        "evidence at this sample size”, not “no effect”. Tests were computed with SciPy by "
        "<c>docs/major_project/stats_extra.py</c>.")
    r.h3("3.6.3 Simulation experiments")
    r.p("The model's outputs are averaged over replications with different random seeds and reported as means with the 5th "
        "and 95th percentiles. Alternatives are compared under common random numbers, sensitivity is tested one assumption "
        "at a time between a low and a high value, and survey-sampling uncertainty is measured by re-running the model on "
        "bootstrap resamples of the 76 respondents. Chapter 4 describes the model and Chapter 6 the experiments.")

    r.h2("3.7 Ethical Considerations")
    r.bullets([
        "Participation was voluntary and anonymous. The form asked for no name, phone number or e-mail address; the PIN "
        "code was used only to define the study area. [Insert the consent statement used in the form.]",
        "The raw export is kept within the project team and is not published. Charts in this report show aggregates only.",
        "The booking platform stores a map pin, device counts, a time slot and an optional landmark, and residents see only "
        "their own booking through a private link. No names or phone numbers are collected.",
        "Third-party data are used under their licences: building footprints under ODbL {c:msbuildings}, map data with "
        "OpenStreetMap attribution {c:osm}.",
        "Screenshots of the operating platform in Chapter 5 show demonstration data created on a local test server, not "
        "real residents.",
    ])

    r.h2("3.8 System Requirements")
    r.h3("3.8.1 Stakeholders")
    r.p("Five groups use the system: residents who want to hand over devices, drivers who collect them, dispatchers and "
        "administrators who run operations, planners and researchers who use the twin and the survey dashboard, and any "
        "member of the public who wants to check a collection record.")
    r.h3("3.8.2 Functional requirements")
    r.table("fr", "Functional requirements", ["ID", "Requirement", "Source"], [
        ["FR1", "Import a survey export (.xlsx or .csv), clean it and report data-quality issues", "Research method"],
        ["FR2", "Show every survey question as a chart with 95% confidence intervals", "Objective 1–3"],
        ["FR3", "Simulate households that copy real respondents on real building locations", "Objective 5, 6"],
        ["FR4", "Let a planner change channels, centres, vans and incentives and see KPIs", "Objective 7"],
        ["FR5", "Compare two scenarios with the same households and random draws", "Objective 6, 7"],
        ["FR6", "Run sensitivity analysis and a survey bootstrap", "Research method"],
        ["FR7", "Let a resident book a free doorstep pickup with location, items, slot and data-wipe request", "Q8, Q11 (book doorstep 55%)"],
        ["FR8", "Let a resident track the booking and the assigned van, and cancel while open", "Q11 (track status 28%)"],
        ["FR9", "Let a driver see stops, share GPS and record collection, weight and wipe method", "Operations"],
        ["FR10", "Let a dispatcher assign vans, manage bookings, export data and create recycler manifests", "Operations"],
        ["FR11", "Issue a signed collection record that anyone can verify", "Q5 (data barrier 30%)"],
        ["FR12", "Stream real bookings and van positions into the twin", "Objective 6"],
    ], widths=[0.55, 3.9, 1.45], font=9.5)
    r.h3("3.8.3 Non-functional requirements")
    r.table("nfr", "Non-functional requirements", ["ID", "Requirement", "How it is met"], [
        ["NFR1", "Reproducibility: every number regenerates from the raw export", "Scripted pipeline, seeded random numbers"],
        ["NFR2", "Transparency: every non-survey input is labelled as an assumption", "Provenance panel and assumption register"],
        ["NFR3", "Privacy: no names or phone numbers; residents see only their own booking", "Data minimisation, private tokens"],
        ["NFR4", "Security: hashed passwords, role-based access, tamper-evident records", "scrypt, sessions, HMAC"],
        ["NFR5", "Usability on phones over mobile data", "Mobile-first pages, three-step booking"],
        ["NFR6", "Low running cost and few dependencies", "Python standard library server, single small instance"],
        ["NFR7", "Maintainability: automated tests for engine, server and pipeline", "50 automated tests"],
    ], widths=[0.6, 2.8, 2.5], font=9.5)
    r.h3("3.8.4 Hardware and software requirements")
    r.table("hwsw", "Hardware and software used", ["Item", "Development", "Deployment"], [
        ["Hardware", "Windows 11 laptop", "AWS EC2 t4g.micro (ARM), 8 GB disk"],
        ["Operating system", "Windows 11", "Amazon Linux 2023"],
        ["Server runtime", "Python 3 (standard library only)", "Python 3.9, SQLite 3.40"],
        ["Simulation and front end", "JavaScript in the browser; Node.js 22 for tests", "Any modern browser"],
        ["Analysis and figures", "Python with SciPy, NumPy, Matplotlib", "Not needed"],
        ["Maps", "MapLibre GL JS {c:maplibre}, CesiumJS {c:cesium}, OSRM {c:luxen2011}", "Loaded by the browser"],
        ["Cloud services", "None", "CloudFront, EC2, S3, SSM Parameter Store, CloudWatch"],
    ], widths=[1.4, 2.4, 2.1], font=9.5)

    r.h2("3.9 Feasibility Study")
    r.p("<b>Technical feasibility.</b> The server uses only the Python standard library and SQLite, and the simulation runs "
        "in the browser, so no specialised hardware or licensed software is needed. Open building footprints cover the study "
        "area well: the Microsoft dataset contains 263,572 footprints in the bounding box of the service area "
        "{c:msbuildings}, whereas an earlier check found far fewer buildings mapped in OpenStreetMap for the same area.")
    r.p("<b>Economic feasibility.</b> The development cost was the team's time. The project's deployment notes estimate the "
        "cloud cost at about US$4.09 per month for the t4g.micro instance and US$3.65 per month for its public IPv4 address, "
        "plus a small disk and low CloudFront traffic, which is within a student budget. The cost of running a real pickup "
        "service is analysed in Section 7.8.")
    r.p("<b>Operational feasibility.</b> Residents need only a phone browser; drivers use the same. The survey showed that "
        "booking a doorstep collection and locating a centre were the two most wanted features, so the service matches "
        "stated needs.")
    r.p("<b>Legal feasibility.</b> A collector is not a registration category under the 2022 Rules, so a real service would "
        "operate as a partner of registered recyclers or producers {c:ewr2022}, and would need a documented data-sanitisation "
        "process to meet its duties under the 2023 data protection law {c:dpdp2023}. These points require professional legal "
        "advice before any commercial launch.")
