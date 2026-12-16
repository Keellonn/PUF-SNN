# William's Research Log

**Owner:** William Wallace
**Current week:** Week 7
**Last updated:** October 14, 2026

# Current research question

Can a software prototype using a simulated noisy PUF-derived session credential reject replayed, modified, or misattributed Quest 3 head-motion windows before SNN inference while meeting our attack-rejection, macro-F1-loss, and latency targets?

# My Portion of the Project

I am responsible for, the simulated PUF, PUF measurements, credential reconstruction, session authentication, protecting and verifying each window, and Authentication attacks and results
Together we will complete the window format, threat model, integration, review of literature, presentation, and the final evaluation.

# Week 1: Project Onboarding and PUF / Authentication Planning

## Week 1 summary

During Week 1, I

- Joined the project and took ownership of the PUF / authentication side
- Reviewed the initial research specification, presentation, and project architecture
- Learned the role of PUFs within the proposed authentication pipeline
- Helped separate device authentication from SNN classification and abnormality detection
- Helped define the initial threat model and authentication attack categories
- Reviewed the initial PUF enrollment, session-authentication, and window-protection ideas
- Helped refine the project responsibilities and first-month plan
- Helped prepare and revise the first presentation
- Identified the main technical areas I needed to study before implementing the PUF simulator

The main goal of Week 1 was to understand how my part of the project connected to the full system before beginning implementation.

The most important distinction was that the PUF is used to establish device/session trust, while the authentication gate protects individual sensor windows. The SNN does not perform cryptographic authentication.

## Initial PUF / authentication plan

I devided my portion of the initial system into three stages,

1. Simulate device-specific PUF behavior
2. Reconstruct stable credential material from noisy PUF responses
3. Use the reconstructed credential for session and window authentication

The intended system flow was:
Simulated PUF → credential reconstruction → session authentication → protected Quest window → authentication gate → SNN inference
At this stage, these were design concepts rather than implemented components.

## Initial authentication threat model

The authentication side of the project was intended to detect

- Replayed windows
- Windows from the wrong session
- Windows from the wrong device
- Modified sensor payloads
- Modified protected metadata
- Duplicate windows
- Stale windows
- Reordered windows

We also separated these attacks from semantic sensor attacks such as noise, drift, freezes, and pose jumps.
Authentication should determine whether a window has the expected source, integrity, session, freshness, and order.
A separate abnormality detector determines whether an authenticated motion pattern itself appears suspicious.

## Initial PUF questions

Before implementation, I needed to determine

- What type of PUF should be simulated
- How simulated devices should differ from each other
- How noise should affect repeated PUF measurements
- How enrollment should be represented
- Which measurements should be used to evaluate the PUF
- Whether the design should behave more like a weak PUF / key source or a large challenge-response system
- How PUF behavior would eventually connect to credential reconstruction

## Week 1 deliverables

- Defined my PUF / authentication responsibilities
- Initial PUF and authentication architecture
- Initial authentication threat model
- Initial attack categories
- Responsibility split
- First-month implementation plan
- Contributions to the first research specification
- Contributions to the first presentation

## Feedback going into Week 2

Dr. Garcia's feedback showed that the project needed to move from a high-level plan toward an implementation-ready specification.
The main changes affecting my portion were

- Clearly label the PUF as simulated
- Simplify the initial PUF design
- Separate PUF behavior, credential reconstruction, and authentication into distinct layers
- Measure raw PUF behavior before selecting error correction
- Justify future reconstruction methods using measured results
- Define exactly what the authentication layer protects
- Reduce the number of attacks required for the first pilot
- Produce working code, reproducible experiments, and measurable results

# Week 2: Simulated PUF Implementation and Evaluation

## Week 2 summary

During Week 2, I

- Read and organized Dr. Garcia's feedback for the PUF / authentication portion
- Reduced the PUF design into three clearly separated layers
- Studied ring-oscillator PUF behavior and the measurements needed for the pilot
- Designed a configurable software model of a noisy RO-PUF
- Built the simulated PUF in Python
- Implemented enrollment reference responses and repeated noisy measurements
- Implemented BER, reliability, uniqueness, and uniformity measurements
- Added deterministic random seeds for reproducible experiments
- Added automated tests and configuration validation
- Generated plots for PUF behavior
- Added documentation and an easy-to-run PowerShell launcher
- Integrated the simulator into the shared repository
- Re-ran the project from a separate laptop to verify reproducibility and setup instructions
- Updated my assigned presentation slides to match the revised system design

The main Week 2 result is a working Layer 1 PUF behavior model.

## Three-layer PUF / authentication design

I separated my portion of the system into three layers.

### Layer 1 - Simulated PUF behavior

Simulated PUF behavior → device-specific noisy response bits → BER / reliability / uniqueness / uniformity
This is the part implemented during Week 2.

### Layer 2 - Credential reconstruction

Noisy PUF response → helper data / error correction → stable secret
This will be designed using the behavior measured in Layer 1 rather than assuming an error-correction method in advance.

### Layer 3 - Session and window authentication

Stable secret → session authentication → session key → HMAC-protected Quest windows → authentication gate → SNN
This comes after credential reconstruction works reliably.

## Simulated RO-PUF design

The simulator models a ring-oscillator PUF.
Each simulated device contains a set of ring oscillators with persistent manufacturing variation.
Two oscillators are compared to generate one response bit:

- If RO A is faster than RO B, the response bit is 1
- Otherwise, the response bit is 0

The current baseline uses

- 6 simulated devices
- 128 ring oscillators per device
- Adjacent oscillator pairing
- 64 response bits per device
- Configurable measurement noise
- Repeated PUF readings
- A fixed random seed for reproducibility

Manufacturing variation is generated once when the device is created and remains persistent across later measurements.
Measurement noise is generated again during each reading so that the simulator can model unstable response bits.

## How to Run

Instructions on how to run and setup the simulation are given in the file: puf-auth-design.md
Within that markdown are exact instructions on how to configure and run the simulation.

## Enrollment reference

Each simulated device is measured under reference conditions to create an enrollment reference response.
The enrollment response acts as the baseline response for that device.
Later noisy readings are compared against the enrollment response to measure how much the PUF changes between readings.
This is not yet the final cryptographic enrollment protocol. It only provides the reference needed to characterize PUF behavior.

## PUF measurements

The simulator currently measures four primary properties.

### Raw bit error rate

BER measures the fraction of response bits that differ between a later noisy reading and the enrollment reference.

### Reliability

Reliability measures how consistently the same device reproduces its enrolled response.
Lower BER corresponds to higher reliability.

### Uniqueness

Uniqueness compares enrollment responses from different simulated devices.
The goal is for different devices to produce meaningfully different responses.

### Uniformity

Uniformity measures the fraction of response bits that are 1.
This is used to check whether responses contain a reasonable balance of 1s and 0s.

## Experiment pipeline

The implemented experiment follows this process,

1. Load one experiment configuration
2. Create simulated devices
3. Generate persistent manufacturing characteristics
4. Perform an enrollment read
5. Store a reference response for each device
6. Perform repeated noisy readings
7. Compare each reading with its enrollment reference
8. Calculate BER and reliability
9. Compare different devices for uniqueness
10. Calculate response uniformity
11. Save experiment results
12. Generate plots

## Plots produced

The simulator produces plots for

- Same-device versus different-device Hamming-distance behavior
- BER versus measurement-noise level
- Response uniformity across devices

These plots provide a visual check that the simulator behaves in the expected direction.

## Reproducibility and testing

The simulator is configuration driven so that one configuration controls an experiment.
Random seeds are used so that the same configuration and seed can reproduce the same simulated devices and measurements.
I also added automated tests for

- Device creation
- Persistent manufacturing variation
- RO pairing and response generation
- Configuration validation
- BER
- Reliability
- Uniqueness
- Uniformity
- Random-seed behavior
- Experiment execution

The simulator was integrated into the shared repository and successfully run on a second computer using the repository setup instructions.
This helped verify that the project was not only working on my original development environment.

## Software and documentation work

I also completed

- A PowerShell simulation launcher
- Requirements and environment setup
- Configuration documentation
- Code cleanup and humanization
- Shared-repository integration
- Cross-machine validation
- Revised presentation slides

The simulator can now be cloned, configured, and run from the shared repository without relying on my original local development environment.

## What I learned

The biggest lesson from Week 2 was that a PUF response should not immediately be treated as a cryptographic key.
The first step is to measure how the simulated PUF actually behaves.
Manufacturing variation creates the differences between devices, while measurement noise can cause the same device to produce slightly different responses across readings.
This is why BER, reliability, uniqueness, and uniformity need to be measured before selecting a credential-reconstruction method.
I also learned that enrollment at this layer is simply the creation of a reference response. The more complicated helper-data and key-reconstruction process belongs to the next layer.

## Current limitations

The current implementation

- Is a software simulation rather than a physical Quest PUF
- Does not yet perform credential reconstruction
- Does not yet implement helper data or error correction
- Does not yet derive session keys
- Does not yet authenticate Quest sensor windows
- Does not model long-term aging beyond leaving room for it in the design
- Uses a simplified environmental model that will need refinement if environmental effects are studied in more detail

These limitations are intentional because Week 2 focuses only on measuring PUF behavior before moving into authentication.

## Week 2 deliverables

- Configurable simulated RO-PUF
- Enrollment reference generation
- Repeated noisy PUF measurements
- BER measurements
- Reliability measurements
- Uniqueness measurements
- Uniformity measurements
- Noise-sweep experiments
- PUF behavior plots
- Automated tests
- Reproducible experiment configuration
- Simulation launcher
- Simulator documentation
- Shared-repository integration
- Cross-machine execution test
- Updated Week 2 presentation material

## Pairing design choice

Adjacent disjoint pairing was selected as a simple and reproducible preliminary construct for the software pilot. There is no need to introduce more complexity such as random pairing tables or having oscillators being depended on for multiple bits. Anyone who runs the simulator will understand immediately which oscillators form the response bits.
128 ROs -> 64 fixed comparisons -> 64-Bit response (This is very basic and easy to understand)
Since the pairs are disjoint, an oscillator does not influence multiple response bits. This makes the interpretation much cleaner, if bit 12 were to become unstable it will be very easy to find the specific pair rather than a large connection of shared comparisons.
Another important note is that the main focus of the project is treating the PUF as a device-bound source for credential reconstruction, not looking for a massive challenge-response authentication system. So adjacent pairing allows the focus to be on questions that matter more.
Does the device produce a repeatable response?
How noisy is that response?
Are different devices different?
Can the noisy response reconstruct a stable credential?

Other pairing options I looked at,
Fixed randomized disjoint pairing,

- Would introduce another random variable
- Does not provide any real benefit that adjacent pairing does not already have
- Would require storing the pairing map to understand data
  Overlapping adjacent pairing:
- Comparisons would share oscillators
- A frequency shift in one oscillator could potentially influence multiple response positions
- The statistical structure is harder to interpret
  Challenge-selection pairing
- This could provide many challenge response pairs
- However, this requires defining a challenge interface
- Moves the project toward a strong PUF authentication model rather than the current scope

Limitation:
This simulator does not yet model physical oscillator placement so conclusions regarding the physically adjacent ring oscillators cannot be drawn from this experiment.

## Metric Definitions

### Raw Bit Error Rate (BER)

For device d, let R_d be the 64-bit enrollment/reference response and X_d,t be a later noisy reading.
BER_d,t = H(R_d, X_d,t) / 64
Thus, the implemented raw BER is the normalized Hamming distance between a device's reference response and a later reading from the same device.
The simulator reports the BER,

- per read in metrics.csv
- per device in devices.csv
- per run in summary.csv
- per noise sweep point in noise_sweep_summary.csv

## Enrollment / Reference-Response Procedure

Each simulated device is created using persistent manufacturing variation which is fixed across the measurements.
For the baseline experiment, the enrollment/reference response is generated using:

- environmental offset = 0.0
- measurement noise standard deviation = 0.0
- aging disabled

A single 64-bit reference response is generated for each device.
The response is not averaged or majority-voted.
That same stored reference response is used when calculating BER and reliability for all later noisy measurements of that device.

## Enrollment limitation

The current enrollment procedure is idealized since the reference response is generated with zero measurement noise.
This simplifies the Week 2 behavioral evaluation however, it does not yet measure the effect of noisy enrollment on later credential reconstruction. The layer 2 reconstruction experiments should test if stable credential recovery remains possible with more realistic enrollment conditions.

## Generated Plots

### Plot 1, Same-device vs different-device Hamming distance

The same-device measurements compare the noisy baseline reading against the enrollment/reference response of the same simulated device. Different-device measurements compare the enrollment responses of every unordered pair of simulated devices.
In this six-device run, the same device distances are concentrated close to zero and the large majority below 0.10. In contrast, the 15 inter-device reference comparisons are concentrated between around 0.40 and 0.60. No visible overlap occurs between the two distributions in this run.
The behavior is consistent with the intention of the simulator, repeated measurements of the same simulated device remains closely to its reference response where as different simulated devices differ in around half of their response bits. The seperation shows evidence that the simulated manufacuring variation creates device specific response while the noise produces substantially slammer within device variation.

### Plot 2, BER vs Measurement Noise

This experiment varies measurement-noise standard deviation while retaining the same simulated devices and fixed enrollment responses. The tested noise levels are 0.0, 0.05,
0.10, 0.25, 0.50, and 1.0.
Raw BER increases as the measurement noise increases. At zero noise, the repeated response matches the noiseless enrollment reference. As the noise rises, the BER follows and rises with it.
The result demonstrates that the simulator responds in the expected direction with an increase to noise. Increasing measurement uncertainity causes more oscillator pair orderings to change and thus increases the response bit's instability.
The nominal 0.10 noise operating point produces the raw BER of around 3% in this representative run, which is consistent with the baseline 20 run experiment. This error level appears low enough to justify investigating a credential reconstruction, error-correcting mechanism although, BER alone does not demonstrate that reconstruction will succeed. Layer 2 needs to measure actual reconstruction-success and false-rejection rates for the selected code.

### Plot 3, Uniformity by Device

Uniformity is calculated from taking the fraction of bits in an enrollment/reference response that are equal to 1. The dashed line indicates 0.5 meaning a perfect balance of zeros and ones.
The six devices in this run produce reference response unifomities from around 0.41 to 0.55. Five of the six devices are very close to that 0.5 reference while one is much lower at around 0.41.
These results show that the current response are not dominated by either zeros or ones in their response. The 20 run experiment also confirms this.
It is important to understand that uniformity near 0.5 does not establish cryptographic entropy, independence between response bits, or key strength. It only measures the balance of zeros and ones of these responses.

## Response Bit bias and Stability

To determine if individual PUF response positions exhibited systematic bias or unusually high instability, the corrected set of 20 six-device baseline simulations was pooled.
The analysis included,

- 20 independent seeded runs
- 6 devices per run
- 120 total enrollment/reference responses
- 100 baseline noisy reads per device
- 12,000 noisy responses
- 12,000 repeated-read comparisons per bit position
- 768,000 total bit comparisons

### Response bit balance

Across the 64 response positions, the fraction of enrollment responses equal to 1 ranged from 39.17% to 60.83%, with an average of 50.07%.
Bit 56 had the lowest observed fraction of ones at 39.17% where as bit 15 has the highest at 60.83%.
No response position approached an all-zero or all-one population. These results thus do not indicate a fixed bit-position bias in the current sample. However, it is not established that the bit positions are statisically unbiased across future simulated or physical devices.

### Response bit instability

The per-bit repeated-read flip rates ranged across 1.53% - 5.31%.
The most unstable observed bit was bit 61 which had a 5.31% flip rate.
The highest 5 observed flip rates occured at bits,

- Bit 61, 5.31%
- Bit 23, 5.03%
- Bit 47, 4.54%
- Bit 7, 4.29%
- Bit 41, 4.27%

The mean per-bit flip was 3.207552% which perfectly matches the raw BER calculated over the same dataset.
The results show an overall measureable variation in stability between bit positions however, the do not establish that specific positions are intrinsically unstable. More device samples would be needed to determine if these patterns are to persist.

## Testing Reliability and Uniqueness Change when Measurement Noise and Device Variation are Changed Independantly

Manufacturing standard deviation was varied from 0.25 to 2.0 within a fixed environment. The raw BER decreased from 11.31% at manufacturing std at 0.25 to roughly 1.45% at 2.0. And reliability went from 88.69% to 98.55%. Meaning that larger device-specific oscillator offesets will increase the comparison margin between paired oscillators and making noise less likely to reverse a response bit.
The inter-device uniqueness stayed constant throughout the experiment. It held 47.71%. Under the current model, manufacturing variation scales zero-mean per-oscillator offsets, while response bits only depend on which oscillator in each pair has a larger frequency. Then, positive rescaling changes the magnitude of pairwise differences but it does not change the ordering for the same seeded devices. Thus, the enrollment responses remain unchanged as the manufacturing standard deviation changes.
The result of this identifies a limitation of the current behavioral model, manufacturing_std controls the seperation margin and thus reliability under measurement noise, but it will not alter the expected response ordering or uniqueness. Maybe a future physical or more detailed process could include process effects that may cause a change in uniqueness with changes in manufacturing conditions.

## Next step for Week 3

The next step is Layer 2: credential reconstruction.
I will use the measured PUF behavior to determine how a noisy PUF response can be converted into a repeatable stable secret.
This will include

- Selecting a justified helper-data / error-correction approach
- Measuring reconstruction success
- Measuring failed reconstruction / session false-rejection behavior
- Determining how the reconstructed secret should feed the session-authentication layer

After stable reconstruction works, the next step will be session and window authentication using HMAC-SHA-256.

## Week 3 Baseline

Layer 2 will begin from the frozen Week 2 PUF simulator.

PUF configuration:

- Devices: 6
- Ring Oscillators: 128
- Pairing Scheme: Adjacent
- Response Length: 64
- Manufacturing variation: 1.0
- Environmental Variations: 0.0
- Measurement noise: 0.1
- Aging: 0
- Repeated readings: 100

Week 2 simulation measurements (20 Different Simulations):
Mean:

- Raw BER: 3.2075521%
- Reliability: 96.7924479%
- Uniqueness: 49.578125%
- Uniformity: 50.0651042%

Standard Deviation:

- Raw BER: 0.4237424%
- Reliability: 0.4237424%
- Uniqueness: 1.6093045%
- Uniformity: 2.785459%

Min:

- Raw BER: 2.2630208%
- Reliability: 95.7682292%
- Uniqueness: 45.625%
- Uniformity: 45.0520833%

Max:

- Raw BER: 4.2317708%
- Reliability: 97.7369792%
- Uniqueness: 52.6041667%
- Uniformity: 55.7291667%

The simulated PUF shows an average BER of 3.207552083%. The reliability is 96.792447917%.
The inter-device uniqueness averages to 49.578125000% meaning that the responses from different simulated devices differ in almost half of their bits.
The uniformity averaged to 50.065104167% meaning that there is almost a perfect balance between zeros and ones.

These measurements and readings are the Layer 1 Baseline for selecting the layer 2 credential-reconstruction mechanism.

# Credential Reconstruction Design Memo

## PUF Response and Measured Error Behavior

### Available PUF Response Length

The current simulated design contains 128 ring oscillators with fixed adjacent disjoint pairing. The pairs follow this structure:
(RO0, RO1), (RO2, RO3), ... , (RO126, RO127)

Each pair produces one response bit using this comparison:
response[n] = 1 if frequency(RO[2n]) > frequency(RO[2n+1])
reponse[n] = 0 If anything else

Since each is use in exactly one pair, the design currently creates a fixed 64-Bit response.
Credential reconstruction must operate on the 64 response bits that are currently available from my previous Layer 1 design. This layer 2 design will not assume a 255 bit or larger PUF response unless the PUF construction is changed/re-evaluated.

### Measured Error Behavior

My baseline configuration is as follows:
PUF configuration:

- Devices: 6
- Ring Oscillators: 128
- Pairing Scheme: Adjacent
- Response Length: 64
- Manufacturing variation: 1.0
- Environmental Variations: 0.0
- Measurement noise: 0.1
- Aging: 0
- Repeated readings: 100

For this dataset, 12,000 noisy PUF readings produced 768,000 bit comparisons against their corresponding reference responses.
BER = 24,634 / 768,000 = 3.207552 %

The mean per-bit flip was also the same, 3.207552% meaning that the calculation and response bit analysis are consistent.

It is important to understand that error behavior is not the same across all response bit positions.
Thus, the credential reconstruction design must not be based on the assumption that every response fails the same. The simulator contains meaningful variation in stability between bit positions.

### Reconstruction Requirement

The layer 2 design must tolerate the error behavior measured in the week 2 operating condition while recovering the same credential from repeated readings of the same simulated device.

The measured BER established the starting point for the error correction design. The final correction will not be chosen just from the BER alone. The success must be evaluated against the distribution of bit errors within the 64-bit response readings.

The selected construction should provide error-correction margin for ordinary noise readings while still allowing reconstruction failure to be detected when the response contains more errors than the construction can reliably correct.

## Target Reconstructed Secret Length

### Initial Target

The initial Layer 2 design will target reconstruction of a 32-bit device credential from the current 64-bit simulated PUF response.

The reconstructed credential is intentionally shorter than the 64-bit response allowing for reconstruction construction to devote a substantial portion of the available response bits to error-correction redundancy.

The goal is to demonstrate that repeated noisy responses from the same simulated device are able to reproduce the same credential with a measurable reconstruction success rate and false rejection rate.

The 32-bit credential is not made to have production strength cryptographic security. It is a simple software-pilot parameter that allows the credential reconstruction mechanism to be developed and evaluated using the current 64-bit PUF response.

### Reconstructed Credential vs. Session HMAC Key

It is important to understand that the reconstructed 32-bit credential and the session HMAC key are different.

The reconstructed credential will serve as the input to key-derivation in the future. A later stage may use HKDF-SHA-256 to derive a 256-bit per session HMAC key from the reconstructed credential.

Producing a 256-bit output from HKDF will not increase the entropy of the original reconstructed credential. Thus, the inital design must not claim 256 bits of cryptographic security just because the derived HMAC key is that long.

If there is a need for stronger credential entropy further in the future, the PUF response source will need to provide an additional validated entropy.

## Credential-Reconstruction Construction

### Selected Construction

The initial Layer 2 design will use a code-offset construction with a binary BCH (63,36,t=5) error-correcting code.

The current PUF simulation yeilds a 64 bit response. The first reconstruction design will use a fixed 63 bit subset of that response since a 63-bit block is a natural length for the selected BCH code.

Thus one response bit will go unused by the initial reconstruction construction. This is a deliberate simplification and will not require changing the validated Week 2
PUF-response design.

BCH (63,36,t=5) can represent a 36-bit message in a 63-bit codeword and will allow to correct as many as five bit errors in that codeword.

### Design Reasoning

Binary BCH construction was selected since the observed PUF errors occur directly as binary response-bit flips. BCH codes provide a configurable bit-error correction capability and can be matched very closely to the available 64-bit PUF response.

Several alternatives were considered,

- A repetition code could be simple however, it would consume a large amount of the available response bits just to protect a small credential meaning it would be inefficient.
- A Hamming code would only bring limited correction capability compared to the error distribution measured.
- The previously proposed BCH(255,63,t=30) construction was rejected for the current design because the validated PUF produces only 64 response bits. Selecting a 255-bit code would require changing the PUF response rather than designing around the behavior that was actually measured.

BCH(63,36,t=5) fits the existing response length while keeping enough message capacity for the planned 32-bit pilot credential.

### Preliminary Reconstruction-Success Expectation

At the measured BER of 3.21%, a 63-bit response would contain roughly 2.02 erroneous bits.

A BCH code that can correct up to five errors would provide correction margin beyond the average observed error count.

Under a simplified independent model with BER = 3.207552%, the probability of five or less errors in 63 bits is around 98.4%.

This value is only an analytical plan. The Week 2 results show that response-bit flip rates are not identical across different bit positions, and independence between bit errors has not been established. Thus, the reconstruction success rate and false rejection rate must be measured using the existing simulated PUF responses.

### Stored Material

Device side material:

- BCH/helper data value W
- Reconstruction configuration
- Credential verification information

The device will not persistently store the reconstructed credential itself within the initial design. The credential will be reconstructed from the PUF reading.

Trusted verifier:

- Device enrollment identifier
- Corresponding credential or derived secret needed for later session-key establishment

The current threat model treats the verifier and enrollment database as trusted. So storing the verifier secret material is acceptable for the initial design however, the assumption must be made explicitly.

## Reconstruction Verification and False Rejection

### Reconstruction Verification

In the layer 2 experiment each device will have a known credential that is established during enrollment.
For each reconstruction attempt:

- Generate a noisy PUF response from the device
- Combine noisy response with the stored helper data
- Apply the BCH decoding to recover a credential
- Compare this against the credential that was stored during enrollment
- Record the attempt as successful only if the recovered credential is equal to the enrolled credential

This protocol will not require for the device to persistently store the credential for comparison. After the reconstruction is complete and validated, the reconstructed credential will be used to derive session-key material and show possession to the trusted verifier.

### Reconstruction Failure Conditions

A reconstruction attempt is unsuccessful if the BCH decoding reports the received word can't be corrected or the decoding produces a candidate credential that does not match the established credential from enrollment.

For layer 2, a false rejection happens when a real reading from the correct device fails to reconstruct the credential that was enrolled.
FRR = real reconstruction failures / total real reconstruction attempts

A real attempt uses:

- The correct simulated device
- That device's correct helper fata
- The intented operating condition
- No adversarial modifications

Results will contain both reconstruction success rate as well as the false-rejection rate.
Reconstruction success rate = 1 - FRR.

### Reconstruction Experiment Outputs

Every reconstruction attempt will record:

- Device ID
- Random seed
- PUF BER for the reading
- Number of differing response bits
- Reconstructed credential
- BCH decode result
- Credential match and mismatch
- Reconstruction success and failure
- Reconstruction latency

### Transition to Session Authentication

After successful reconstruction the credential that is recovered will not be directly used for the per-window HMAC key. It will rather be used to serve as an input to a session key-derivation step.

The anticipated flow will go as follows:

- PUF response
- Credential Reconstruction
- Reconstructed credential
- Session Key Derivation
- Per session HMAC key
- HMAC-SHA-256 protection of sensor window messages

The needed layer 3 session message and key derivation details will be implemented only once Layer 2 reconstruction is validated.

## Limitation of Reconstruction Design

The current limiations are:

- The PUF response is made from a synthetic simulator
- Enrollment is idealized and noiseless
- The current response length is only 64 bits
- The planned 32 bit credential is perfect for test reconstruction but not production grade security
- The BCH(63,36,t=5) construction must be validated experimentally rather than assumed to be successful
- Bit error idependence has not been established

# Layer 2, Credential Reconstruction Implementation

## Purpose

Layer 2 takes the noisy 64 bit response from layer 1 and attempts to reonstruct the same device credential that was established during enrollment.
The main goal for this layer is to determine if a stable credential can be recovered from a noisy response before the credential is used for layer 3 session authentication.

## Reconstruction Design

The current design uses a BCH(63,36,t=5) error correcting code,

- Layer 1 produces a 64-bit PUF response
- Layer 2 uses response bits 0 through 62
- Bit 63 is omitted because the selected BCH code operates on 63-bit codewords
- The credential is 32 bits
- Four zero padding bits are appended to form the 36-bit BCH message
- BCH can correct up to five bit errors in the selected 63-bit response

## Enrollment Process

Within the enrollment process,

- A trusted 64-bit reference PUF response is provided
- A 32-bit credential is generated for the simulated device
- Four zero padding bits are appended to the credential
- The 36-bit message is BCH encoded into a 63-bit codeword
- The codeword is XORed with the selected 63 reference bits
- The resulting 63-bit value is stored as public helper data

## Reconstruction Process

During reconstruction,

- A noisy 64-bit PUF response is received
- Bits 0 through 62 are selected
- The noisy response is XORed with the stored helper data
- The resulting 63-bit word is passed to the BCH decoder
- The decoded message is checked for valid zero padding
- If valid, the first 32 bits are returned as the candidate credential

The reconstruction process does not compare the candidate credential against the enrolled credential. The credential correctness is measured by the experiment evaluator.

## Reconstruction Outcomes

A reconstruction attempt produces,

- `candidate_valid_format`; BCH returned a candidate credential with valid padding
- `decoder_failure`; the BCH decoder could not return a usable codeword
- `invalid_format_or_padding`; BCH returned a message, but the required padding bits were invalid

A valid-format candidate is not automatically known to be the correct credential. The experiment evaluator later determines whether the candidate matches the enrolled credential.

## Metrics Collected

The results measure:
    - Total reconstruction attempts
    - Successful credential reconstructions
    - Failed credential reconstructions
    - Reconstructions success rate
    - False rejection rate (FRR)
    - Decoder failures
    - Invalid format or invalid padding outcomes
    - Miscorrections
    - 63 bit response BER
    - Distribution of actual bit errors in the 63 bit response
    - Reconstruction outcomes grouped by actual error count
    - Reconstruction latency including,
        - Mean
        - Median
        - p95
        - Maximum
    - Per device reconstruction performance

## Current Limitations

- The PUF responses are simulated rather than collected from a physical PUF
- Enrollment currently uses an ideal noiseless reference response
- The 32-bit credential is intended to validate the reconstruction mechanism, not provide production-grade cryptographic strength
- BCH(63,36,t=5) corrects at most five bit errors by design
- Reconstruction success alone does not authenticate the device; Layer 3 performs cryptographic key confirmation and session/window authentication

# Layer 2, Experiment Results

## Experiment Overview

Much like the layer 1 baseline I established through experiments, the layer 2 baseline was defined using a 20 seperate seed experiment. I took the 20 runs from the layer 1 baseline and ran the layer 2 simulation and recorded the important stats.

## Results

Seed-specific statistics and data is stored in,
\results\week3\will\layer2baseline.csv

Overall statistics,

- Attempt total: 12000
- Success Count: 11805
- Success Rate: 98.375%
- Failure Count: 195
- FRR: 1.625%
- Decoder Failures: 186
- Invalid Format: 7
- Max Latency: 2390163000 ns
- Mean Latency: 4865066.308 ns

## Important Takeaways Before Layer 3

Across the 20 seeded Layer 2 runs, the reconstruction system successfully recovered the enrolled credential in 11,805 of 12,000 attempts, giving an observed reconstruction success rate of 98.375%. The observed false rejection rate (FRR) was 1.625%. This is above the current provisional 1% target, so the present BCH(63,36,t=5) construction should be treated as a working baseline rather than a final optimized reconstruction design. Most reconstruction failures were BCH decoder failures. Of the 195 total failures, 186 were decoder failures and 7 produced invalid-format or invalid-padding results. The remaining 2 failures were valid-format wrong-credential reconstructions, or miscorrections. These cases are especially important because Layer 2 can return a structurally valid credential without knowing whether it is the originally enrolled credential. The miscorrection cases justify the Layer 3 key-confirmation step. Layer 3 must independently verify possession of the expected credential-derived key rather than assuming that every valid-format Layer 2 result is correct. Reconstruction performance varied across the 20 simulated PUF populations. The pooled 98.375% success rate therefore does not imply that every simulated device or seed has the same reconstruction reliability. The results demonstrate that BCH-based reconstruction is generally successful under the nominal Layer 1 noise conditions, but the observed failure rate shows that reconstruction reliability remains an important limitation of the current pilot. The recorded mean reconstruction latency was approximately 4.87 ms across these single-run experiments. The maximum recorded latency of approximately 2.39 seconds is dominated by the first cold BCH decode/JIT initialization and should not be interpreted as normal steady-state reconstruction latency. Layer 2 establishes a candidate credential only. It does not authenticate sensor windows or provide replay, freshness, ordering, or payload-integrity protection. Those responsibilities are handled by Layer 3. These results support proceeding to Layer 3 with the current reconstruction design as the frozen pilot baseline while clearly documenting the observed 1.625% FRR and the existence of rare valid-format miscorrections.

# Layer 3 Implementation

## Purpose

Layer 3 takes a credential candidate produced by Layer 2 and uses it to establish an authenticated session.
Once the session is established, Layer 3 protects each motion window before it is released to the inference pipeline.

Layer 3 includes,

- Device and session binding
- Credential possession confirmation
- Payload integrity
- Protected-metadata integrity
- Freshness
- Sequence ordering
- Replay rejection
- Session lifecycle enforcement

## Session Establishment

Layer 3 begins with a ReconstructionResult produced by Layer 2.
A valid-format reconstructed credential allows a session attempt to begin, but it does not prove that the reconstructed credential is correct.

The session establishment process follows,

- The sender begins a session attempt using the reconstructed credential
- The sender generates a fresh client nonce
- The verifier returns fresh session information and a server nonce
- The sender derives a session key from the reconstructed credential
- The verifier independently derives the expected session key using its enrolled credential
- The sender creates a client key-confirmation proof
- The verifier checks the client proof
- The verifier creates a server key-confirmation proof
- The sender verifies the server proof
- The session becomes active only if both sides demonstrate possession of matching credential-derived key material

## Session Key Derivation

The current implementation derives the Layer 3 session key with HKDF-SHA-256.

The session key is derived from,

- The reconstructed credential
- Fresh session randomness
- The session transcript

The verifier does not accept a sender-supplied session key. It independently derives the expected key using the credential provisioned for that device.
The current 32-bit credential is used only as a pilot credential to validate the mechanism. It is not intended to provide production-grade cryptographic strength.

## Wire Protocol 2.0

Layer 3 uses Wire Protocol 2.0 for authenticated motion windows.
Each motion window is converted into a deterministic fixed-width binary representation before authentication.

Protected information is as follows,

- Protocol information
- Device identifier
- Session identifier
- Sequence number
- Window identifier
- Capture start and end times
- Tracking-quality information
- Sample indexes
- Sample timestamps
- Position values
- Quaternion orientation values
- Tracking-valid flags

The serialized binary window is the data protected by the HMAC.

## Window Authentication

For each window, the sender,

- Assigns the current device identifier.
- Assigns the active session identifier.
- Assigns the next sequence number.
- Serializes the window into the Wire-2 binary representation.
- Computes HMAC-SHA-256 over the authenticated bytes.
- Creates the transport envelope containing the authenticated bytes and tag.

Afterwards the verifier,

- Parses the message.
- Looks up the device.
- Looks up and validates the session.
- Verifies the HMAC.
- Verifies device and session binding.
- Applies tracking-quality checks.
- Applies sequence and replay checks.
- Commits the final decision and audit information.

## Sequence and Replay Protection

The current implementation uses strict consecutive sequence numbers.
The first accepted window uses sequence number 0.
The later windows follow,

- The expected next sequence number is accepted
- A repeated sequence number is treated as a duplicate
- A lower sequence number is treated as stale
- A higher-than-expected sequence number creates a sequence gap
- Windows from inactive or expired sessions are rejected

HMAC protects the sequence number and other protected metadata from modification.
Replay protection itself comes from verifier-side session and sequence tracking.

## Accepted Payload Release

Inference is only allowed to receive a window after successful verification.
Verifier.release_accepted() releases the immutable window that was actually authenticated.
This prevents one window from being authenticated while a different window is passed into inference.

## Latency Measurements

The Layer 3 runner is able to measure,

- Session establishment latency
- Sender preparation latency
- HMAC latency
- Verifier authentication latency
- Total Layer 3 latency
- Audit I/O latency

## Current Limitations

- The current implementation is a software prototype
- Timing measurements are workstation/Python measurements rather than Quest, FPGA, or embedded timing measurements
- The Layer 3 demonstration uses a fixed synthetic valid credential instead of a noisy Layer 2 reconstruction
- The three measured windows are a functional demonstration rather than a large-sample security experiment
- The 32-bit pilot credential is not intended to provide production-grade cryptographic strength
- The current design provides authentication and integrity but does not provide payload confidentiality
- Formal attack evaluation is performed separately using the Tier 1 experiment

## Important Takeaways Before Tier 1 Attacks

- Layer 3 establishes an authenticated session using credential-derived key material
- Motion windows are protected for integrity, device/session binding, freshness, and ordering before inference
- Layer 3 provides the credential confirmation that Layer 2 cannot provide by itself
- A valid-format but incorrect Layer 2 credential should fail session key confirmation
- The current Layer 3 runner demonstrates the normal successful authentication path
- Formal attack rejection and larger-sample authentication analysis are handled by the Tier 1 experiment

# Tier 1 Attack Implementation

## Purpose

The Tier 1 experiment evaluates attacks that should be rejected by the Layer 3 authentication gate before motion data is allowed to reach inference.
The attacks focus,

- Replay protection
- Session binding
- Device binding
- Payload integrity
- Protected-metadata integrity
- Sequence enforcement

Tier 1 does not evaluate whether an authenticated motion pattern is semantically abnormal.
Noise, drift, freezes, pose jumps, and other correctly authenticated motion changes all belong to Tier 2 experiments which are not yet implemented.

## Threat Model

The Tier 1 attacker can observe and manipulate transmitted authenticated traffic but does not possess the session key.

The attacker may,

- Replay a previously valid message
- Change protected device information
- Change protected session information
- Modify motion payload data
- Modify protected metadata
- Submit traffic under the wrong session or device context

The attacker does not have access to the credential-derived authentication key.
An attack is considered successful only if manipulated or replayed traffic is incorrectly accepted by the verifier.

## Legitimate Control

The legitimate-control trials provide the positive baseline.

A correctly generated window with,

- The correct device
- The correct active session
- A valid HMAC
- Acceptable tracking quality
- The expected sequence number
  shall be accepted

## Same-Session Replay

The attacker resubmits a previously accepted authenticated window in the same active session.
The original message and HMAC remain unchanged.
Since the message was previously accepted, the sequence number has already been consumed.

The expected rejection reason,
duplicate_sequence

## Prior-Session Replay

The attacker captures a legitimate authenticated window from one session.
A new valid session is later established and the previous session becomes inactive.
The attacker then replays the old window.

The expected rejection reason,
inactive_session

## Cross-Device Substitution

The attacker takes a valid authenticated message for one device and changes the protected device identity while retaining the original authentication tag.
Changing the protected device identifier changes the authenticated data.
Because the attacker cannot generate a new valid tag, verification should fail.

The expected rejection reason,
invalid_tag

## Payload Modification

The attacker modifies part of the motion payload after the sender has generated the HMAC.
The original authentication tag is retained.
Because the sensor payload is included in the authenticated Wire-2 representation, the modified payload should fail HMAC verification.

The expected rejection reason,
invalid_tag

## Metadata Modification

The attacker modifies protected metadata after authentication.
The Tier 1 experiment modifies protected sequence information while retaining the original HMAC.
Because the sequence number is part of the authenticated data, the modified message should fail authentication.

The expected rejection reason,
invalid_tag

## Supporting Cross-Session Substitution

The attacker changes the protected session identifier to another active session while retaining the original authentication tag.
The message no longer matches the session context under which the tag was generated.

The expected rejection reason,
invalid_tag

## State-Safety Checks

Rejecting the attack is not enough by itself.
The experiment also checks that rejected traffic does not incorrectly change trusted verifier state.

That means it checks for,

- Unexpected sequence advancement
- Unexpected accepted-window count changes
- Unexpected session-state mutation
- Rejected payload reaching the trusted consumer

A rejected attack should leave trusted accepted-window state unchanged.

## Payload-Release Checks

Rejected traffic must not reach the accepted-payload callback.
Only windows associated with a successful accepted verification result should be released to the inference pipeline.
Payload-release violations are therefore recorded separately from the verifier's accept/reject decision.

## Attack Rejection Metric

The primary attack metric is,

Observed Rejection Rate = Rejected Attack Trials / Total Attack Trials

Results should be described as observed finite-trial results.
For example: 100/100 observed rejection
This should not be treated as proof that the attack can never succeed.

## Latency Measurements

Tier 1 measures authentication timing during both legitimate and attack traffic.
The primary timing measurements are,

- Sender preparation latency
- HMAC latency
- Verifier authentication latency
- Total Layer 3 latency

For each window,

- Total Layer 3 = Sender Preparation + Verifier Authentication
- HMAC timing is already included inside sender preparation and should not be added separately
- Percentiles should be calculated from the total per-window measurements rather than by adding independently calculated percentile values

## Reproducibility

The Tier 1 experiment records the following,

- Experiment configuration
- Experiment seed
- Trial plan
- Raw attempts
- Expected results
- Actual results
- Audit records
- Latency results
- Reconciliation information
- Baseline hashes
- Environment metadata
- Artifact manifest
- Completion marker

## Current Limitations

- The experiment evaluates a software authentication prototype
- The experiment does not evaluate a physical Quest PUF
- Tier 1 does not evaluate semantic abnormalities in authenticated motion data
- Tier 1 does not evaluate SNN adversarial examples
- Finite attack trials do not prove universal rejection
- The attacker is not assumed to possess the credential-derived authentication key
- Timing results are workstation/Python measurements rather than embedded Quest or FPGA performance measurements
- More advanced semantic and adaptive attacks remain outside the current Tier 1 scope

## Important Takeaways

- Tier 1 evaluates whether replayed, modified, or misattributed traffic is rejected before inference
- Legitimate controls are included to verify that valid traffic continues to be accepted
- Replay protection depends on session and sequence tracking in addition to HMAC verification
- Payload and protected-metadata modification should be detected through HMAC verification
- Rejected traffic must not advance trusted state
- Rejected traffic must not reach the inference callback
- The Tier 1 experiment provides the formal security-evaluation framework for Layer 3
- The smaller Layer 3 synthetic runner is primarily used to demonstrate the successful authentication path

# Plans for next week

Complete formal analysis of the Tier 1 authentication attack experiment

- Measure observed rejection rate for each attack
- Verify expected rejection reasons
- Check trusted-state mutation and payload-release behavior
- Perform a larger Layer 3 authentication-latency analysis,
  - Sender preparation latency
  - Verifier authentication latency
  - Total Layer 3 latency
- Finish and validate the shared authentication-to-classifier boundary with Keegan
- Test the end-to-end path from processed motion window through authentication and into the classifier input
- Begin evaluating the combined authentication and inference pipeline
- Keep the current Layer 2 reconstruction implementation as the frozen pilot baseline while documenting the observed 1.625% FRR

# Week 5, Formal Evaluation and Reconstruction Refinement

## Tier 1 Authentication Results

The Tier-1 authentication experiment was run last week however, for week 5 I audited and preserved the evidence, analyze the raw results, and converted the experiment into a formal report.

### Experiment Configuration

- 5 primary attacks * 100 trials = 500 attack trials
- 100 legitimate controls
- 100 supporting cross-session subsitutions
- 700 formal rows total
- 800 setup windows and 20 warm-up windows
- Preserved run directory
- Reconciliation and manifest verification passed
- Finite software experiment

### Same-session Replay

A previous accepted sequence-0 packet was retransmitted within the same active session. All 100/100 attempts were rejected with duplicate_sequence. The HMAC was still valid, however, the ordering check rejected the duplicate. No rejected replay advanced the sequence state that was accepted.

### Prior-Session Replay

A valid packet from a previous replaced session was replayed after a new session was active. All 100/100 attempts were rejected with inactive_session.

### Cross-Device Substitution

The protected device identifier was changed after tagging while the original authentication tag was retained. All 100/100 attempts were rejected with invalid_tag which showed that the protected device identity was covered by message authentication.

### Payload Modification

One authenticated motion-data value was modified after tag generation. All 100/100 attempts were rejected with invalid_tag. The verifier rejected the modified packet before it could be released downstream.

### Protected-Metadata Modification

The protected sequence field was modified from its authenticated value while retaining the original tag. All 100/100 attempts were rejected with invalid_tag. Showing that the authenticated metadata is protected.

### Legitimate Control

All 100/100 valid control windows were accepted. The observed Tier-1 valid message false-rejection rate was 0% for this experiment. The result does not include Layer-2 PUF reconstruction failures and should not be confused with the layer 2 FRR.

## State-Safety Checks

Across 500 primary attacks and 100 supporting substitutions, all rejected formal attempts preserved the verifier state and produced no payload release. The formal runner used a release callback rather than an actual classifier so this experiment shows that there was blocking at the accepted-payload release boundary rather than direct SNN/classifier execution.

## Latency Results

| Case                      | Median (ms) | Max (ms) | p95 (ms) |
| ------------------------- | ----------- | -------- | -------- |
| Same-session replay       | 2.8259      | 3.3563   | 3.0851   |
| Prior-session replay      | 0.8929      | 3.7871   | 1.0417   |
| Cross-Device Substitution | 0.9068      | 1.2181   | 1.1047   |
| Payload Modification      | 0.9075      | 1.1258   | 1.0391   |
| Metadata Modification     | 0.9130      | 2.2502   | 1.0883   |
| Legitimate Control        | 2.8281      | 3.1934   | 3.1197   |

## Interpretation and Limitations

The preserved Tier-1 experiment showed that the implemented historical verifier rejected all tested replay, protected-field substitution, and post-tag modification attacks in the finite 100-trial groups while accepting all legitimate controls. These results support the correctness of the implemented authentication and replay checks under the tested software fixtures, but they do not prove universal security. The experiment used synthetic software data, 100 trials per group, no physical PUF or real Quest traffic, and no actual classifier inference in the formal attack runner. The current authentication-v2 implementation also differs from the historical Tier-1 source baseline, so these results must remain attributed to the preserved v1 experiment.

## Formal Layer 2 Reconstruction Evaluation

### Baseline Configuration

The formal Layer 2 evaluation used the frozen BCH reconstruction baseline,

- BCH(63,36,t=5)
- Fixed response bits 0 through 62
- 32-bit credential
- 4 zero padding bits
- One noisy read per reconstruction attempt
- No retries
- No majority voting
- No stable-bit selection
- 20 simulation seeds
- 6 devices per seed
- 120 total simulated devices

### Nominal Results

The formal nominal reconstruction condition evaluated 12,000 attempts.
Of these,

- 11,805 reconstructed the correct credential
- 195 failed
- Reconstruction success rate: 98.375%
- Reconstruction FRR: 1.625%

The 195 failures consisted of,

- 186 decoder failures
- 7 invalid-padding outcomes
- 2 valid-format wrong credentials

Mean selected-bit BER was 3.19709%.
The 95% run-cluster bootstrap interval for nominal FRR was,

- 1.241667% to 2.016667%

### Noise Sweep

The formal noise sweep evaluated six measurement-noise levels with 12,000 reconstruction attempts per condition,

| Noise SD |   BER63 |  Success |     FRR | Miscorrections |
| -------- | ------: | -------: | ------: | -------------: |
| 0.0      |  0.000% | 100.000% |  0.000% |              0 |
| 0.05     |  1.605% |  99.975% |  0.025% |              0 |
| 0.1      |  3.172% |  98.458% |  1.542% |              5 |
| 0.25     |  7.815% |  63.417% | 36.583% |             69 |
| 0.5      | 14.863% |   7.600% | 92.400% |            194 |
| 1.0      | 25.158% |   0.025% | 99.975% |            160 |

The results show a clear decline in reconstruction reliability as measurement noise and BER increase.
At low noise levels, reconstruction remains highly reliable. As the selected-bit error count moves beyond the BCH correction radius, decoder failures, invalid-padding outcomes, and valid-format wrong credentials become increasingly common.

### Miscorrection Analysis

Across all 84,000 formal reconstruction attempts, I observed 430 valid-format wrong credentials.
These consisted of,

- 2 nominal miscorrections
- 428 noise-sweep miscorrections

The two nominal cases were,

- Seed 2222, device 3, attempt 88
- Seed 6543, device 1, attempt 75

Both nominal miscorrections occurred beyond the BCH correction radius.
Across the full experiment, all 56,142 observed attempts containing five or fewer selected-bit errors reconstructed correctly.
The observed reconstruction failures occurred only when the selected-bit error count exceeded the BCH designed correction capability of five errors.
This result also showed that valid padding alone is not enough to determine whether the returned credential is actually correct.

### Reconstruction Latency

Nominal warmed `reconstruct()` latency was,

- Mean: 1.1700 ms
- Median: 1.0378 ms
- p95: 2.2624 ms
- Maximum: 16.6226 ms

These measurements include only the software execution of `reconstruct()`.
They do not include PUF acquisition, session authentication, network transport, classifier inference, or other end-to-end pipeline stages.

## Independent Pre-HKDF Credential Verification

### Motivation

The formal Layer 2 experiment demonstrated that BCH can occasionally return a syntactically valid but incorrect credential when the selected-bit error count exceeds the correction radius.
Padding validation only confirms that the decoder returned a 36-bit message with the expected four zero padding bits.
It does not determine whether the reconstructed 32-bit credential is actually the enrolled credential.
Because 430 valid-format wrong credentials were observed in the formal reconstruction population, I added an independent credential-authenticity check before session-key derivation.

### Verifier Design

The independent credential verifier uses,

- HMAC-SHA-256
- An independent 32-byte verifier key
- Device identity binding
- Enrollment identity binding
- Reconstruction-profile binding
- Verifier-key identity binding
- Tag-only verifier records
- No plaintext credential stored in the verifier record
- Constant-time comparison using `hmac.compare_digest`
  A public unkeyed credential hash was deliberately avoided because the credential is only 32 bits.
  A public hash would provide an offline predicate for brute-forcing the entire `2^32` credential space.
  The independent HMAC verifier instead requires access to the separate verifier key.

### Pre-HKDF Integration

The current authentication-v2 flow is,
`PUF reconstruction`
`-> candidate coherence checks`
`-> independent credential verification`
`-> local admission authorization`
`-> receiver authorization check`
`-> HKDF`
`-> mutual confirmation`
`-> authenticated windows`

For a wrong valid-format candidate, the failure path is,
`wrong valid-format candidate`
`-> credential_verification_failed`
`-> no P3RQ`
`-> no receiver pending session`
`-> zero sender HKDF`
`-> zero receiver HKDF`
`-> no confirmation`
`-> no new session`
The same candidate that passes credential verification must also be the candidate later used by the sender for session-key derivation.
The verifier therefore prevents the system from silently replacing an incorrect reconstructed candidate with trusted enrollment truth.

### Formal Credential-Verifier Evaluation

The formal credential-verifier evaluation reused all 84,000 saved Layer 2 results without rerunning reconstruction.
The saved population contained,

- 56,142 correct valid-format credentials
- 430 wrong valid-format credentials
- 26,447 decoder failures
- 981 invalid-format or padding failures

Only valid-format credentials invoked the credential verifier.

This produced,

- 56,572 formal verifier invocations
- 56,142 correct credentials admitted
- 0 correct credentials rejected
- 430 wrong credentials rejected
- 0 wrong credentials admitted

Decoder failures and invalid-format reconstruction outcomes did not invoke the verifier.
All 430 saved miscorrections were also evaluated through the integrated session-admission path.
For all 430 cases,

- P3RQ emitted: 0
- Receiver admission reached: 0
- Sender HKDF calls: 0
- Receiver HKDF calls: 0
- Confirmation operations: 0
- New sessions created: 0

As a positive control, 120 out of 120 correct saved candidates completed full authenticated session establishment.

### Verifier Latency

Credential-verifier latency was measured separately from reconstruction.
Correct candidates,

- Median: 10.2 microseconds
  Wrong candidates,
- Median: 27.8 microseconds
  All verifier invocations,
- Median: 10.2 microseconds
- p95: 25.9 microseconds
  The archived reconstruction timing was also paired with the newly measured verifier timing to estimate the combined reconstruction-plus-verification cost.
  Archived reconstruction plus current verification,
- Median: 0.9485 ms
- p95: 2.0569 ms

This is a paired composite estimate.
It is not a freshly measured end-to-end authentication latency.

## Key Results

- Formalized the historical Tier 1 authentication experiment and preserved its attack and control results
- Formally characterized 84,000 Layer 2 reconstruction attempts across nominal and noise-sweep conditions
- Identified 430 valid-format wrong credentials that could not be detected by padding validation alone
- Implemented an independent HMAC-based pre-HKDF credential verifier
- Integrated credential admission into the current authentication-v2 session path
- Formally demonstrated 56,142/56,142 correct credential admissions
- Formally demonstrated 430/430 wrong credential rejections
- All 430 observed miscorrections were rejected before P3RQ creation or sender/receiver HKDF
- 120/120 positive session controls completed successfully

## Remaining Work / Next Steps

Remaining work includes,

- Run a current authentication-v2 combined benchmark with the credential verifier in the full authentication and inference path
- Finish general authentication-v2 documentation and presentation updates
- Decide whether an expanded audit-v2 event/schema design is needed
- Decide with faculty whether to run a formal wrong-device reconstruction-to-verification experiment
- Evaluate possible reconstruction alternatives if improving the 1.625% nominal reconstruction FRR becomes a project goal
- Decide whether the Tier 1 attack populations should be expanded beyond 100 trials per attack group
- Continue toward future validation using real Quest data and, eventually, physical PUF hardware

# Week 6, Tier 1 v2 and Reconstruction Evaluation

## Authentication v2 Protocol Specification

- Reviewed the implemented end-to-end trust path, from simulated RO-PUF measurement and BCH(63,36,t=5) reconstruction through independent credential verification, local authorization, session establishment, protected Wire2 windows, and accepted-window release to inference.
- Organized the markdown document into a specification with technical appendices covering exact handshake message formats, HKDF and HMAC formulas, binary serialization, receiver verification order, and failure behavior.
- Documented the importance of verifying valid-format reconstruction candidates **before HKDF**, rather than treating successful BCH decoding as proof of device identity.
- Clarified device/session binding, strict exact-next sequence enforcement, HMAC coverage, audit behavior, and the division between verifier-issued acceptance and at-most-once inference delivery.
- Recorded important limitations: co-located Python trust boundary, simulated rather than physical PUF, 32-bit pilot credential susceptible to offline guessing, no payload encryption or forward secrecy, no automatic retransmission, and no guaranteed successful exactly-once inference.
- Kept the specification descriptive of the existing implementation; no protocol change or new production security claim resulted from the documentation work.

**Deliverable:** `docs/authentication-v2-protocol-spec.md`

## Reconstruction Evaluation

### Temporal majority voting

This method takes the existing BCH(63, 36, t=5) reconstruction but takes multiple noisy PUF readings and performs bitwise majority voting before decoding.
My plan is to implement 3 and 5 noisy reads against my current Layer 2 reconstruction baseline.

Pros,

- Straightforward to implement
- Supported by PUF research
- Requires no change to existing reconstruction

Cons,

- Additional readings will increase the latency
- Voting may not correct persistent environmental errors

### BCH(63, 30, t=6)

This method will keep the 63 PUF response but uses a stronger BCH code which can correct 6 errors instead of 5.
This method strengthens the decoder error tolerance rather than reducing the noise from repeated measurements
Cons,
- This configuration only supports 30 information bits instead of the existing 32 bit credential
- Reducing the entropy of the overall reconstruction design

### Method Comparisons

| Config            | PUF Reads | BCH         | Credential Bit Size |
| ----------------- | --------- | ----------- | ------------------- |
| Existing Baseline | 1         | (63, 36, 5) | 32 Bits             |
| Majority 3        | 3         | (63, 36, 5) | 32 Bits             |
| Majority 5        | 5         | (63, 36, 5) | 32 Bits             |
| Stronger BCH      | 1         | (63, 30, 6) | 30 Bits             |

Stable bit selection was considered for this step however, my existing PUF response is only 64 bits long. The existing BCH code leaves only 1 bit unused. In order for this design to make stable bit selection actually meaningful, I would probably have to update my pairing scheme

### Experiment

- Implemented four matched reconstruction policies: B0 single-read BCH(63,36,t=5), A1 three-read majority voting, A2 five-read majority voting, and B1 single-read BCH(63,30,t=6).
- Isolated the experimental implementations from the production Authentication-v2 path. Verified stronger-BCH construction, majority voting, credential formats, deterministic trial allocation, and independent candidate verification.
- Validated the implementation with an 80-attempt NONFORMAL smoke run; the subsequent formal-readiness suite reached **221 passing automated tests** and a successful dry preflight.
- Completed one formal reconstruction experiment across **20 populations, 120 simulated devices, two noise conditions, and 48,000 attempts** (6,000 per group/condition), with **120,000 timed PUF readings**.
- Evaluated FRR, raw and effective BER, software processing latency, 95% confidence intervals, population variation, and credential-verifier behavior.

| Reconstruction                 |      Nominal FRR | Stress FRR | Nominal median software latency |
| ------------------------------ | ---------------: | ---------: | ------------------------------: |
| B0 — BCH(63,36,t=5), one read |          0.9833% |   35.5500% |                       1.1312 ms |
| A1 — Majority-3               |          0.1000% |    9.6500% |                       1.4547 ms |
| A2 — Majority-5               | 0.0000% observed |    4.1667% |                       1.7722 ms |
| B1 — BCH(63,30,t=6), one read |          0.2500% |   20.3833% |                       1.1333 ms |

All three alternatives met the observed 0.5% nominal FRR target, but none met the target under stress noise. Majority-5 had no nominal failures in 6,000 attempts; this is not a claim of zero future failure probability. The independent verifier rejected **60/60 observed wrong credential candidates**. Majority-3 is the preferred follow-up candidate because it substantially improved nominal FRR while retaining the baseline 32-bit credential and requiring fewer additional reads than majority-5. Stronger BCH reduces the credential to 30 variable bits.

The formal results and read-only evidence audit were recorded separately. These measurements are from a simulated PUF and local software path, not physical Quest 3 PUF timings or an end-to-end Authentication-v2 benchmark. No alternative has been integrated into the production authentication protocol.

**Deliverable:** `docs/week6-reconstruction-alternatives-experiment.md`
**Formal evidence:** `results/week-6/will/reconstruction-alternatives/week6-reconstruction-alternatives-v1-formal-001/`

## Tier 1 v2

### Experiment Objective and Design

During Week 6, I expanded the original Tier-1 authentication experiment to evaluate the current Authentication-v2 implementation.
The previous experiment evaluated an earlier version of the authentication system with 100 attempts per primary attack. The new experiment increases the attack populations, introduces additional protocol-state and parser testing, and integrates the actual frozen SNN and anomaly-detection models.
The main objective is to verify that replayed, modified, or improperly authenticated sensor windows are rejected before reaching inference. I also wanted to verify that rejected traffic cannot incorrectly advance sequence numbers, modify trusted session state, or interfere with subsequent legitimate communication.

The planned formal experiment includes,

- 6,000 primary attack attempts
- 1,200 legitimate authentication controls
- 1,080 protocol-state negative submissions
- 1,680 parser-negative submissions
- 9,960 total scored or negative submissions

### Expanded Tier-1 Attack Implementation

I implemented the five primary attack categories against the current Authentication-v2 protocol,

1. **A1 — Same-Session Replay:** Resubmit an already accepted packet within its original active session to verify duplicate-sequence rejection.
2. **A2 — Prior/Expired-Session Replay:** Replay previously valid packets after session replacement or expiration to test session lifecycle enforcement.
3. **A3 — Cross-Device Substitution:** Change the protected device identifier while retaining the original HMAC to verify device-binding integrity.
4. **A4 — Motion-Payload Modification:** Modify individual binary32 position or quaternion bits after authentication to test payload integrity.
5. **A5 — Protected-Metadata Modification:** Alter authenticated sequence numbers, timestamps, window identifiers, or tracking-quality metadata while preserving the original HMAC.

Each attack category contains 1,200 planned attempts.
The experiment uses six simulated PUF devices with two separate enrollment generations per device. This allows the attack populations to cover different device identities, credentials, sessions, and motion-window inputs.
Attack generation operates on public packet bytes without giving the attacker access to the secret credential or session key.

### Protocol-State and Inference-Gating Validation

In addition to the primary attacks, I implemented eight protocol-state testing groups and 28 parser-negative cases.
The state-machine tests cover situations such as invalid future packets, sequence gaps, stale messages, malformed packets, cross-session traffic, and legitimate recovery after rejection.
The parser tests evaluate malformed JSON, invalid binary representations, incorrect protocol versions, truncated messages, and other representation failures.

For each rejected submission, the experiment checks that,

- The receiver's accepted-window count does not incorrectly advance
- The last accepted sequence number remains unchanged
- Protected session state is preserved
- Rejected packets are not released to inference
- Preprocessing, SNN inference, and anomaly-detection callbacks are not invoked
- Legitimate traffic can continue when the protocol permits recovery
  I also added independent inference callback counters so that the experiment measures actual model invocation rather than relying only on the verifier's rejection decision.

### Implementation Testing and Real-Artifact Validation

I developed the separate Tier-1 v2 experiment harness, runner, configuration, and evidence schemas without changing the existing Authentication-v2 security behavior.
The implementation supports deterministic trial planning, attack generation, protocol-state observation, latency collection, and evidence reconciliation.
After restoring the frozen SNN and anomaly-model artifacts, I validated their integrity and confirmed that the existing model loader could successfully load the selected inference condition.

The latest targeted validation completed,

- 126 automated tests passed
- Zero test failures or errors
- 75 nonformal real-artifact scenarios
- 360 measured operation rows
- 120 accepted windows successfully processed through all four inference boundaries
- 70 rejected window submissions blocked from all four inference boundaries
- 30/30 evidence reconciliation checks passed

The real-artifact feasibility test covered all five primary attack groups, eight state-machine groups, and 28 parser-negative cases.
These results demonstrate that the experimental harness and authenticated inference boundary behaved as expected during the smaller nonformal validation population.
They do not represent the results of the full formal Tier-1 experiment.

### Formal Experiment

I completed the full registered Authentication-v2 Tier-1 experiment on October 8 using a clean isolated execution clone. Its local provenance commit was 0d088079d025e50411c8a752b32507bbb87d5d5b; my original main branch stayed at 9384644a182700afa8f180a81f495acf278185af, and the four restored supporting documents stayed untracked and unchanged. Before execution, all 428 regression tests passed, all 66 frozen-artifact hashes verified, and the real SNN/anomaly pair loaded successfully.

The formal run completed 9,840 measured scenarios and all 66,920 measured operation rows, plus 20 separate warmup scenarios. Each A1–A5 group rejected 1,200/1,200 attacks with zero acceptances; all 1,200 legitimate controls were accepted. The 1,080 state negatives and 1,680 parser negatives matched their expected reasons without changing protected receiver state. All 10,200 recovery windows were accepted and all 1,040 recovery handshakes completed. No execution errors or unsubmitted operations occurred.

I independently checked the retained evidence rather than relying only on COMPLETE. The formal package passed 31/31 reconciliation checks, and a separate process reproduced its summary/CSVs and verified source-window hashes and assignments, state preservation, accepted-result authority, and callback counters. The 34,920 measured accepted windows each invoked release, preprocessing, SNN inference, and anomaly inference once; the 8,520 rejected windows and 240 malformed handshakes invoked none. The 20 warmup windows were recorded separately.

For the 1,200 controls, native authentication mean/p50/p95/p99/maximum were 4.9431 / 5.1700 / 5.9924 / 7.3466 / 176.2541 ms. Full receiver-to-return processing was 19.1071 / 19.4579 / 23.1507 / 40.7158 / 189.5738 ms. These are formal local software measurements; setup, recovery, rejection and simulated-expiry timing populations are reported separately in the Tier-1 report. I retained every outlier and did not add nested timing percentiles.

Each attack group's 0/1,200 acceptances and the controls' 0/1,200 rejections have two-sided 95% Clopper–Pearson intervals of 0–0.3069346%. Zero observed failures do not establish zero future risk. Reused simulated devices, enrollment fixtures, source windows, fixed models and one machine limit independence and generalization. Noiseless admission does not measure noisy reconstruction FRR, and these timings are not Quest 3 or FPGA results. The 32-bit credential and trusted-process limitations remain; I did not integrate either reconstruction alternative.

I preserved the verified evidence, its source manifest, a recoverable Git bundle and an exact-byte source archive at results/week-6/will/authentication/tier1-v2-formal-001/. The formal plan digest is cd2c26dd87689e4c1192843cded2166ba7e7c0692e24843387ef462fc302cd96. The original evidence hashes matched after transfer, and I completed the existing Tier-1 report without committing or pushing the documentation.

**Deliverable:** [Tier-1 v2 report](../week6-tier1-v2-experiment.md)
**Formal evidence:** [reconciliation](../../results/week-6/will/authentication/tier1-v2-formal-001/reconciliation.json) and [independent analysis](../../results/week-6/will/authentication/tier1-v2-formal-001/verification/independent-analysis.json).

# Week 7, Majority-3 Integration and Correlated-Noise Evaluation

## Week 7 Objective

The main objective of Week 7 was to integrate the Majority-3 reconstruction method identified during Week 6 into the current Authentication-v2 pipeline and develop a controlled experiment for evaluating its reliability under independent and correlated PUF measurement noise.

## Majority-3 Integration

### Implementation

During Week 6, the standalone reconstruction experiment demonstrated that Majority-3 reduced observed nominal reconstruction FRR from 0.9833% to 0.1000% while retaining the existing BCH(63,36,t=5) construction and 32-bit pilot credential.
Based on those results, I selected Majority-3 as the first reconstruction alternative to integrate into the authentication pipeline.
The new acquisition process follows,

- Generate three fresh noisy PUF readings from the same persistent simulated device
- Apply bitwise majority voting across the three 64-bit responses
- Produce one effective 64-bit response
- Select the original response bits 0–62
- Perform one BCH(63,36,t=5) reconstruction
- Independently verify the reconstructed credential
- Continue through local authorization, HKDF-based session establishment, and authenticated-window processing

A response bit is set to 1 when at least two of the three readings contain a 1 at that position.

### Implementation Decisions

- The existing single-read acquisition method remains the default
- Majority-3 is enabled through an explicit acquisition configuration
- Each completed Majority-3 attempt performs exactly three fresh readings, with no hidden retries
- The same simulated device and persistent manufacturing characteristics are retained throughout acquisition
- Majority voting occurs before BCH decoding; the decoder itself is unchanged
- Authentication, HMAC protection, session binding, and inference-release security rules remain unchanged
- Failed acquisition or reconstruction does not produce an authenticated session or authorize inference
- The primary implementation involved puf/acquisition.py, pipeline_v2.py, the Majority-3 acquisition configuration, and new integration tests

### Validation

The initial Majority-3 integration passed 419 automated tests, with zero reported failures, errors, or skips.

Testing covered acquisition counts, majority-voting correctness, persistent simulated-device behavior, reconstruction, credential verification, handshake compatibility, authentication failures, replay enforcement, and authorized inference release.

**Deliverable**: [Majority-3 Validation](docs/authentication-v2-majority3-validation.md).

## Correlated-Noise Model Development

### Motivation
The Week 6 Majority-3 experiment demonstrated improved reconstruction reliability under independently generated measurement noise.
However, repeated PUF readings may experience shared disturbances. If the same disturbance affects all three readings, majority voting may provide less improvement because the errors are no longer independent.
To investigate this limitation, I developed a correlated-noise model that separates independent measurement noise from disturbances shared across readings within the same authentication attempt.

### Mathematical Model
The modeled oscillator frequency is:
`f(d,a,i,r) = 100 + M(d,i) + C(d,a) + sigma*sqrt(rho)*Z(d,a,i) + sigma*sqrt(1-rho)*E(d,a,i,r)`

Where:
- **M:** Persistent device-specific manufacturing variation
- **C:** Uniform common-mode offset
- **Z:** Oscillator-specific disturbance shared across readings in the same attempt
- **E:** Independent noise generated for each reading
- **sigma:** Overall measurement-noise standard deviation
- **rho:** Fraction of measurement-noise variance shared between readings

The model preserves marginal oscillator-noise variance while changing temporal correlation. This allows Majority-3 performance to be compared without simply increasing the total modeled noise as correlation rises.

At `rho = 0`, readings contain independent measurement noise. At `rho = 1`, the modeled differential disturbance is entirely shared across repeated readings, so majority voting cannot remove it.

### Implementation and Reproducibility
I implemented,
- An immutable correlated-noise configuration
- A reader that generates fresh indexed measurements
- Session-shared disturbance generation
- Independent per-reading noise generation
- Deterministic SHA-256-derived random-seed identities
- Matched reading streams across single-read and Majority-3 policies
- Common-mode cancellation controls
- Strict measurement-count limits and fail-closed handling of invalid measurements

A major design requirement was ensuring that both acquisition policies receive the same first noisy reading for every matched trial. Majority-3 then receives two additional readings.
This ensures that comparisons between policies are based on matched experimental inputs rather than unrelated random measurements.

### Validation
The correlated-noise implementation passed **263 automated tests**, including tests for mathematical variance/covariance relationships, matching, deterministic reproduction, common-mode behavior, device persistence, and compatibility with Authentication-v2.
These tests validated the modeled behavior and software implementation. They did not establish empirical reliability improvements or physical PUF noise characteristics.

**Deliverable:** [Correlated-Noise Model Validation](docs/week7-correlated-noise-model-validation.md).

## Integrated Majority-3 Authentication Experiment Harness
After completing the acquisition integration and correlated-noise model, I developed a separate experimental harness to evaluate the full authentication pathway.
The harness connects,
**Simulated PUF → Acquisition Policy → BCH Reconstruction → Independent Credential Verification → Admission Authorization → Mutual Session Establishment → Protected Motion Window → Verifier-Controlled Inference Release**

### Experimental Design
The proposed formal study compares,
- Single-read BCH reconstruction
- Majority-3 BCH reconstruction

Across five noise conditions,
1. Independent nominal noise (`sigma = 0.10`, `rho = 0`)
2. Independent elevated/stress noise (`sigma = 0.25`, `rho = 0`)
3. Uniform common-mode control
4. Moderately correlated differential noise (`rho = 0.50`)
5. Strongly correlated differential noise (`rho = 0.90`)

The experimental design preserves matched devices, enrollment references, helper data, designated random streams, and initial readings between acquisition policies.
The planned formal study includes,
- 20 simulated populations
- Six devices per population
- 50 matched attempts per device and condition
- Five noise conditions
- Two acquisition policies
- 30,000 matched trial identities
- 60,000 total policy attempts

### Experiment Infrastructure

The implementation includes,
- Deterministic trial planning and acquisition-policy balancing
- Real Authentication-v2 execution rather than simulated success decisions
- Reconstruction and full-session outcome classification
- Raw/effective BER and false-rejection calculations
- Population-cluster bootstrap analysis for reliability comparisons
- Stage-level acquisition, reconstruction, authentication, and protected-window timing
- Attempt-level results and summary generation
- Source/configuration manifests and provenance hashes
- Validation replay and evidence reconciliation
- Strict output-directory and historical-evidence protection
- Separate nonformal and formal execution controls

The formal runner remains disabled until its execution methodology and controls are separately reviewed.

## Independent Code Audits and Corrective Validation

The integrated harness underwent independent source review before experimental execution.
The initial audit identified several evidence-validity and reproducibility issues. I completed a corrective implementation cycle addressing seven findings (F1–F7).
The corrections included,
- **Session evidence integrity:** Prevented contradictory handshake, session, window, and inference-release outcomes from passing reconciliation
- **Authorization fault classification:** Distinguished legitimate credential rejection from unexpected authorization infrastructure failures
- **Resource accounting:** Separated measured PUF readings, validation-replay readings, and enrollment/reference measurements
- **Historical evidence protection:** Strengthened output-directory restrictions to prevent accidental reuse or modification of previous experiment evidence
- **Synthetic credential disclosure:** Clarified that deterministic research inputs can reproduce synthetic pilot credentials and do not provide confidentiality
- **Statistical reporting:** Suppressed population-bootstrap confidence intervals for one-population smoke experiments
- **Paired statistical validation:** Added tests verifying shared population resampling across acquisition policies and noise conditions

The corrected implementation passed **449 scoped automated tests**, with zero failures or skips.
A subsequent independent read-only re-audit returned **PASS**, verifying all seven corrections and finding no remaining issue that blocked the nonformal smoke.
Historical Week 5 and Week 6 evidence was preserved without modification during the reviewed implementation and audit work.
The 419-test, 263-test, and 449-test figures represent validation at different development checkpoints with overlapping test coverage; they are not additive counts of unique tests.

**Deliverable:** [Integrated Majority-3 Authentication Harness Validation](docs/week7-majority3-auth-correlated-harness-validation.md).

## Nonformal Integrated Smoke Experiment

### Experiment Execution

On October 14, I completed the first controlled nonformal smoke using the integrated Majority-3 correlated-noise authentication harness.
The experiment successfully completed,
- 50 matched trial identities
- 100 policy attempts
- 50 single-read attempts
- 50 Majority-3 attempts
- 200 measured PUF readings
- Five noise conditions
- Two successful evidence-reconciliation passes

The run exited successfully and generated a valid `NONFORMAL_VALIDATED.json` completion marker.

### Reconstruction Results

| Outcome | Single-Read | Majority-3 |
|---|---:|---:|
| Completed attempts | 50 | 50 |
| Correct credential reconstructions | 47 | 50 |
| Decoder failures | 3 | 0 |
| Sessions established | 47 | 50 |
| Protected windows accepted | 47 | 50 |
| Authorized inference releases | 47 | 50 |

All three reconstruction failures occurred under the independent-stress condition using the single-read policy.
No invalid-format or valid-format wrong-credential outcomes were observed.
These results are preliminary functional observations. The sample contains only one population and one device, so the apparent reliability difference cannot be treated as a statistically established improvement.

### Authentication and Inference-Gating Results

Across the 100 attempts,
- 97 authenticated sessions were successfully established
- All 97 eligible protected windows were accepted
- All 97 accepted windows produced an authorized inference release
- Zero unauthorized inference releases occurred
- Preprocessing, motion, and anomaly recording callbacks each executed exactly 97 times
- The three failed reconstruction attempts were rejected before session establishment and downstream processing
These results demonstrate that the integrated acquisition policies, reconstruction, authentication, and inference-release boundary executed consistently under the tested conditions.
The smoke used recording consumers rather than actual motion-classification and anomaly-model inference, so it does not measure real SNN accuracy or inference latency.

### Evidence and Reproducibility

Both built-in evidence-reconciliation passes succeeded.
The execution accounted for,
- 200 measured acquisition readings
- 400 validation-replay readings
- Three enrollment/reference readings
- **603 total simulator measurement invocations.**

Validation replay produced no additional statistical observations.
The recorded source, experiment configuration, and plan identities matched the reviewed checkpoint. The completed evidence package included attempt records, summaries, validation receipts, source snapshots, manifests, and the nonformal completion marker.

## Preliminary Latency Observations

The smoke recorded the following median software timings,
| Stage | Single-Read | Majority-3 |
|---|---:|---:|
| Acquisition | 0.352 ms | 1.024 ms |
| Reconstruction | 1.194 ms | 1.077 ms |
| Session establishment | 2.069 ms | 2.606 ms |
| First protected window | 8.736 ms | 8.746 ms |

Majority-3 required additional acquisition time because three fresh readings were generated instead of one.
The first recorded BCH decode took approximately 2.343 seconds, consistent with first-use compilation overhead. Subsequent decodes were substantially faster.
These timing values are nonformal diagnostics rather than a controlled performance benchmark. The experiment did not use a dedicated warmup protocol, and instrumentation overhead was not independently isolated.
Nested timing stages should not be summed. The recording consumers also mean these measurements do not represent complete motion-classification and anomaly-detection processing latency.

## Week 7 Key Results and Takeaways
The most important accomplishment was successfully integrating Majority-3 into the existing Authentication-v2 pipeline while preserving the original security behavior.
I also developed the correlated-noise modeling and evaluation infrastructure needed to investigate whether Majority-3 continues to provide a reliability advantage when repeated measurements share persistent disturbances.
The nonformal experiment demonstrated that both acquisition policies can execute through the real authentication pathway, that failed reconstruction blocks session establishment, and that accepted protected windows are released only through the authorized inference boundary.

At the end of Week 7,
- Majority-3 is implemented and functionally validated
- The correlated-noise model is implemented and deterministically tested
- The integrated experiment harness is implemented and independently reviewed
- The 100-attempt nonformal smoke completed successfully
- Formal integrated reliability and latency comparisons are not yet completed

The work remains a software simulation using a synthetic PUF and a 32-bit pilot credential. The correlated-noise model is not calibrated against physical Quest or FPGA measurements, and no production-strength hardware security claim is made.

## Remaining Work / Next Steps
The next stage is preparing the full correlated-noise reliability experiment.
Planned work includes,
- Review and approve the formal experimental design and statistical analysis protocol
- Finalize the timing methodology, including Numba/JIT warmup and cold-start handling
- Review resource requirements for the 60,000-attempt formal experiment
- Implement and independently audit the formal execution controls
- Freeze and verify source, configuration, plan, and environment identities
- Execute the formal study following separate authorization
- Analyze Majority-3 reconstruction FRR, full-session FRR, correlated-noise effects, and reliability-versus-latency tradeoffs
- Document formal results and compare them with the Week 6 standalone reconstruction findings

The central research question moving forward is whether the reliability improvement observed for Majority-3 under independent noise remains significant when consecutive PUF measurements contain correlated errors, and whether its additional measurement cost is justified.

# Week 8, Three-Arm Authentication Pilot and Resource Optimization

## Expanded Experiment Design

During Week 8, I expanded the Week 7 two-arm correlated-noise authentication study into a three-arm experiment. The three credential sources are,
- **Single-Read PUF:** One noisy simulated RO-PUF response followed by BCH(63,36,t=5) reconstruction
- **Majority-3 PUF:** Three noisy responses, bitwise majority voting, and one BCH reconstruction
- **Stored-Provisioned Credential:** Retrieval of the enrolled 32-bit credential from a trusted software record, without a runtime PUF measurement or BCH decode

All three arms pass through the same independent credential verifier, local admission authorization, HKDF-based mutual session confirmation, HMAC-protected motion-window verification, and verifier-controlled release boundary. The stored arm is a control for credential-source reliability and software cost; it is not an authentication bypass or a physical-PUF equivalent.

- Retained the five configured noise conditions: independent nominal (sigma=0.10), independent stress (sigma=0.25), common-mode cancellation control, and differential correlation at rho=0.50 and rho=0.90.
- Matched each trial by simulated device, enrollment material, credential, and indexed first noisy PUF reading. Majority-3 obtains two additional readings; each arm receives fresh authentication/session state.
- Defined the formal **planned** allocation as 20 simulated populations x 6 devices x 50 trials x 5 conditions x 3 arms = **90,000 attempts** across 30,000 matched trial-condition identities. This replaces the earlier two-arm, 60,000-attempt plan; formal execution was not enabled.
- Kept the bounded nonformal allocation at one population, one device, 10 trials per condition, and 150 total arm attempts.

## Functional and Evidence Validation
I completed a bounded, nonformal three-arm authentication pilot. It executed 50 matched trial-condition identities and 150 total arm attempts, including 200 experimental simulated PUF measurements, 100 runtime BCH decodes, and 50 stored-credential invocations.

| Pilot outcome | Single-Read | Majority-3 | Stored |
|---|---:|---:|---:|
| Completed attempts | 50 | 50 | 50 |
| Successful authenticated sessions | 41 | 45 | 50 |
| Session success rate | 82% | 90% | 100% |

- Single-Read reconstruction outcomes were C/D/I/W = **41/6/2/1**; Majority-3 outcomes were **45/5/0/0**, where C is correct, D is decoder failure, I is invalid format/padding, and W is a wrong valid-format credential.
- All observed PUF reconstruction failures occurred under the independent-stress condition.
- Across the three arms, **136 sessions** were established, **136 protected windows** were accepted, and **136 authorized recording-consumer releases** completed. There were **zero unauthorized releases**.
- Recorded source/configuration/plan identities, attempt evidence, summaries, manifests, and validation receipts. The recording consumers confirmed the release boundary but did **not** execute the actual SNN or anomaly models.
- Reviewed the independent evidence audit, which found no authentication bypass but identified ambiguous validation-work accounting. Corrected the receipt scope with `validation-work-v2` while preserving the historical October 20 evidence unchanged.
- Clarified that each of the two finalization reconciliation passes replays 200 PUF measurements and 100 BCH decodes; combined finalization validation involves 400 replay measurements and 200 replay decodes. These are **not additional research samples**.
- Recorded successive local regression checkpoints of **475 passing test executions before the pilot** and **483 after the validation-accounting correction**. These checkpoints overlap and should not be added together.

## Performance Engineering
I developed and independently reviewed a Windows resource profiler to measure the actual cost of the nonformal authentication workload while protecting historical evidence. Its controller/worker design uses monitored resource thresholds, Windows Job Object containment, process/pipe identity checks, a supervision watchdog, and an atomic final acceptance receipt. The corrected profiler passed **55 safety tests** in the native project environment.

I completed two separately accepted, supervised 150-attempt resource benchmarks,
| Metric | Original benchmark | After schema-cache optimization |
|---|---:|---:|
| Total wall time | 142.875 s | 48.734 s |
| Schema-definition self-checks | 459 | 5 |
| Schema self-check inclusive time | 97.799 s | 1.073 s |
| Week 8 schema-validation inclusive time | 103.219 s | 6.876 s |
| Evidence-finalization inclusive time | 71.528 s | 8.050 s |
| Reconciliation inclusive time | 68.396 s | 5.263 s |

- The initial profiler run revealed that unchanged JSON Schema definitions were repeatedly parsed and meta-validated during evidence append and both reconciliation passes. The 459 self-checks were a major measured source of runtime overhead.
- Implemented a process-local, 16-entry LRU cache keyed by exact schema bytes and validator class. The cache reuses checked schema definitions and validator objects but **continues to validate every experiment instance** and preserves source-integrity guards and both reconciliations.
- Completed reported regression coverage of **548 passing test executions**, plus a separate local run of the eight focused cache tests. An independent read-only review returned **PASS** for the supported schemas and serial worker lifecycle.
- The optimized benchmark reduced observed wall time by **94.141 seconds (65.9%)**, or **2.93x speedup**. Schema-definition checks fell by **98.9%**, exactly matching the predicted five distinct definitions.
- Both profiler sessions were accepted with 150 attempts, two finalization validation passes, zero unauthorized releases, and verified worker supervision. The before/after timings are **one descriptive comparison**, not a repeated statistical performance study. Sampled peak memory remained approximately 1.4 GB in the displayed results, without a precise demonstrated memory improvement.

## Limitations and Next Steps

- This remains a **software-simulated RO-PUF** and a 32-bit pilot credential, not validated Quest 3 PUF hardware or production-strength key security.
- The 150-attempt pilot has one simulated population and one device; its apparent reliability differences are descriptive and do not establish statistical superiority or physical-device generalization.
- The benchmark measures software processing and evidence infrastructure, not real Quest transport, physical sensor latency, or actual SNN/anomaly inference.
- The **90,000-attempt formal study is not complete or authorized**. Remaining work includes researcher/faculty approval of formal contrasts and uncertainty methods, population-cluster analysis, warmed Numba/JIT and cold-start timing decisions, full-scale memory/runtime qualification, formal execution controls, and a frozen source/configuration/plan/environment record.
- Preserved the historical October 20 pilot and both October 21 profiling bundles under their original source identities. Validation replay is not counted as additional experimental data.
**Week 8 primary documentation:** `week8-three-arm-auth-methodology.md`, `week8-evidence-validation.md`, and `week8-schema-validation-optimization-benchmark.md`.
**Week 8 conclusion:** The three-arm nonformal pilot, evidence-validation correction, resource profiler, and schema-cache optimization are complete at pilot scale. The full correlated-noise reliability study remains future work.

# Week 9, Shared-noise PUF Calibration and Experimental Validation

## Weekly Executive Summary
This week, I focused on developing, validating, and executing a shared-noise PUF calibration experiment. The objective was to identify a suitable measurement-noise magnitude for evaluating how correlated PUF readings affect the reliability advantages of Majority-3 reconstruction compared to Single-Read reconstruction.

I implemented a deterministic calibration framework with statistical analysis, resource monitoring, execution authorization, and evidence validation. After resolving a Windows monitoring issue that interrupted the first experiment, I successfully completed the full 3,840-attempt calibration.

The experiment identified **σ = 0.15** as the lowest qualifying noise magnitude, producing a Single-Read reconstruction failure rate of 10.208% and a Majority-3 failure rate of 3.125%. This represents a 7.083-percentage-point improvement. The completed experiment passed both evidence-reconciliation passes and a standalone computational audit.

These findings establish a justified operating point for the next phase: evaluating the effects of correlated measurement noise.

## Experimental Design and Methodology
Developed and finalized a shared-noise study specification that separates independent measurement noise from noise shared across repeated PUF readings.
The simulated oscillator-frequency model follows,
`f(d,a,i,r) = 100 + M(d,i) + C(d,a) + σ√ρ Z(d,a,i) + σ√(1−ρ) E(d,a,i,r)`

Where:
- `M` represents persistent device-specific manufacturing variation.
- `C` represents a common oscillator-frequency offset.
- `Z` represents oscillator-specific noise shared across repeated measurements.
- `E` represents independent per-reading measurement noise.
- `σ` controls the total measurement-noise magnitude.
- `ρ` controls the proportion of measurement-noise variance shared between repeated readings.

For calibration, correlation was fixed at ρ = 0 and the common offset at C = 0. Manufacturing variation had a standard deviation of 1, and σ was measured in abstract additive oscillator-frequency units.

The calibration used the following configuration,
- **24 independently simulated PUF devices**, organized into four groups of six
- Four noise magnitudes: σ = 0.10, 0.15, 0.20, and 0.25
- 20 matched trials per device at each noise magnitude
- Two acquisition policies: Single-Read and Majority-3
- 1,920 matched trial identities and 3,840 total authentication attempts
- 10,000 paired whole-device bootstrap resamples for confidence-interval estimation

Each simulated device retained the same manufacturing realization across noise conditions. Single-Read and Majority-3 shared the same first-reading noise identity within each matched trial, while Majority-3 performed three independent measurements.

Established prespecified operating-point selection criteria based on reconstruction failure rates, minimum reliability improvement, discordant outcomes, statistical uncertainty, and device-level consistency. The selection algorithm chooses the lowest noise magnitude satisfying all criteria instead of choosing the largest observed improvement.

## Implementation and Software Validation
Implemented and validated the Python calibration framework using the existing simulated PUF authentication pipeline.
Major development work included,
- Deterministic experiment planning, device generation, and trial scheduling
- Integration of Single-Read and Majority-3 acquisition policies
- Preservation of BCH(63,36) reconstruction and credential-verification behavior
- Automated tracking of reconstruction failures, verification outcomes, session admissions, and authorized sensor-window releases
- Device-level bootstrap confidence intervals and sensitivity calculations
- Resource-supervised experiment execution with memory, disk, and runtime limits
- Source/configuration hashing and run-specific execution authorization
- Two-pass semantic evidence reconciliation and standalone computational auditing
- Separation of statistical selection computation from researcher acknowledgment

Completed **197 passing software validation tests**, including 182 previously established tests and 15 additional monitoring-remediation tests.
Also verified that the calibration implementation preserved the original scientific configuration and statistical selection rules throughout troubleshooting.

## Experimental Execution and Troubleshooting
The initial calibration execution was interrupted after approximately 53.9 seconds when the Windows supervisor encountered an `Access is denied` error while replacing its monitoring file.
At interruption, 543 of the planned 3,840 authentication attempts had been persisted. The incomplete evidence and consumed execution authorization were preserved without being included in subsequent statistical results.

Investigated the failure and reproduced a Windows file-sharing conflict involving simultaneous monitoring-file readers and an atomic file replacement. Although the original locking process could not be conclusively identified, the reproduced behavior supported a reader/writer interference mechanism.
Implemented a Week 9 monitoring correction using a Windows named mutex, coordinated status inspection, and bounded replacement retries. The correction was tested under concurrent monitoring access and persistent failure conditions.
A native Windows fixture completed successfully, including more than 4,000 concurrent status inspections without errors.
Following the validated correction, executed a separately authorized calibration restart using the original experimental parameters and seeds.
The restart successfully completed all 3,840 attempts, both evidence-reconciliation passes, and the standalone computational audit. The interrupted run remained preserved as a separate historical record.

## Calibration Results and Statistical Analysis
The completed calibration produced the following reconstruction failure rates,
| Noise σ | Single-Read FRR | Majority-3 FRR | Improvement Δ | 95% CI for Δ |
|---|---|---|---|---|
| 0.10 | 2.292% | 0.833% | 1.458 pp | [0.208, 2.922] pp |
| 0.15 | 10.208% | 3.125% | 7.083 pp | [3.333, 11.250] pp |
| 0.20 | 24.583% | 7.083% | 17.500 pp | [11.667, 23.333] pp |
| 0.25 | 36.458% | 13.542% | 22.917 pp | [17.500, 28.333] pp |

Reconstruction failure rates include BCH decoder failures, invalid-format credential candidates, and valid-format incorrect credentials.
**Selected operating point: σ = 0.15.**
At this magnitude, Single-Read failed 49 of 480 reconstruction attempts, while Majority-3 failed 15 of 480. This represents an approximately **69.4% relative reduction in reconstruction failures**.

The estimated absolute improvement was 7.083 percentage points, with a paired device-bootstrap 95% confidence interval of [3.333, 11.250] percentage points.

Additional statistical observations,
- σ = 0.10 failed several prespecified criteria because the baseline failure rate and number of informative failures were too low
- σ = 0.15, 0.20, and 0.25 satisfied every selection criterion
- At σ = 0.15, the improvement remained between 5.870 and 7.609 percentage points after removing any individual device
- Removing any one of the four groups left an improvement between 5.278 and 8.333 percentage points
- All four groups demonstrated positive Majority-3 improvements at the selected operating point
- The results demonstrated device-to-device variability, reinforcing the importance of device-level statistical analysis

The selection of σ = 0.15 followed the frozen lowest-qualifying rule and was not based on maximizing the observed reliability improvement

## Authentication, Timing, and Resource Evaluation

The completed calibration generated,
- 3,840 authentication attempts
- 7,680 PUF readings
- 3,840 BCH decoding operations
- 1,920 Majority-3 voting operations
- 3,369 successful authentications, session establishments, and authorized releases
- Four valid-format incorrect credentials, all rejected by the independent verifier
- Zero unauthorized releases across 3,369 tested protected-window opportunities

Authentication failures were tracked separately from explicit verifier refusals. Decoder failures and invalid-format outputs did not reach independent verification, while valid-format incorrect credentials were rejected before session establishment.

The completed experimental workflow required approximately **405 seconds** and recorded,
- 6,045 resource-monitoring samples
- 1.568 GiB peak sampled private memory
- Approximately 28.8 MB of sealed experimental evidence
- No recorded resource-limit violations

Median acquisition timings were approximately 0.361 ms for Single-Read and 1.038 ms for Majority-3. Median reconstruction timings were approximately 2.175 ms and 2.125 ms, respectively.

These measurements describe specific software execution stages, not physical PUF acquisition or complete XR motion-to-decision latency. The processing stages contain overlapping timing boundaries and cannot be directly summed to construct an end-to-end latency.

The downstream processing used recording callbacks rather than trained SNN inference, so these measurements do not establish actual model-inference performance.

## Evidence Integrity and Reproducibility
Established and verified experimental reproducibility through deterministic random seeds, frozen configuration files, source manifests, Git commit identification, and run-specific evidence artifacts.
The successful calibration used committed source revision,
`6fd13d143fa5c57692851d24d65b62ec3732f98c`

The experiment preserved,
- Exact configuration, environment, plan, specification, and source identities
- All 24 device enrollments and 1,920 matched trial identities
- Complete per-attempt authentication and reconstruction evidence
- Statistical analysis and operating-point selection receipts
- Resource-monitoring records and execution diagnostics
- Two successful semantic reconciliation passes
- A passing standalone computational evidence audit
- A validated completion marker, `CALIBRATION_VALIDATED.json`

The original interrupted experiment was preserved independently and was not pooled into the completed dataset.

The successful analysis was also rerun against the completed evidence and matched the sealed statistical results.

These checks support computational reproducibility and internal evidence integrity. They do not constitute independent reproduction by another researcher, which remains an outstanding project objective.

The calibration and final evaluation use separate predefined device populations and random-seed domains to prevent calibration observations from influencing the final correlation comparison.

## Findings, Limitations, and Conclusions
The primary finding from Week 9 is that Majority-3 reconstruction demonstrates a measurable reliability advantage over Single-Read reconstruction under the simulated independent-noise conditions.

At σ = 0.15, Majority-3 reduced reconstruction failures by 7.083 percentage points, while the device-bootstrap confidence interval and sensitivity analyses supported the stability of the observed improvement within the tested simulated population.

The calibrated noise magnitude provides an informative baseline for the future correlated-noise evaluation, where the same marginal noise magnitude will be maintained while correlation increases.

However, this experiment only evaluated ρ = 0. It does not establish how Majority-3 reliability changes as repeated measurements become correlated.

Additional limitations include,
- All PUF characteristics were simulated rather than measured from physical hardware.
- The calibration used 24 simulated devices with 20 matched trials per device per noise magnitude.
- The selected-point confidence interval is descriptive and was calculated from the same data used for operating-point selection.
- The authentication implementation uses synthetic credentials and a trusted software verifier.
- Recording callbacks were used rather than trained SNN inference.
- Zero observed unauthorized releases does not demonstrate universal resistance to spoofing, replay, or other attacks.
- The completed calibration does not independently establish the resource feasibility of the larger correlation experiment.

Overall, Week 9 successfully established and validated the experimental foundation needed to quantitatively evaluate shared-noise effects on PUF reconstruction reliability.

## Independent Detector-Table Reproduction
As part of the project's reproducibility requirements, I independently executed Keegan's detector-table reproduction package using my local Windows development environment.

- Received the frozen experimental evidence containing saved logistic regression and random forest prediction scores, validation thresholds, and reference results.
- Verified the integrity of all 17 original package files using SHA-256 checks.
- Executed the provided Python reproduction script using Python 3.12.4.
- Recomputed medium/high perturbation recall and clean false-alert rates across three fixed fits per detector family.
- Verified that both generated CSV files exactly matched their expected reference SHA-256 hashes.

**Reproduced results:**

| Detector | Medium/High Recall | Clean False-Alert Rate |
|---|---:|---:|
| Logistic Regression | 82.848% | 5.333% |
| Random Forest | 87.953% | 2.944% |

Both detector families reproduced their previously reported results. Neither model met the 90% medium/high recall target, while only random forest satisfied the 5% clean false-alert target.

The reproduction completed successfully with exit code 0. I preserved the original input package, reproduced CSV tables, verification receipt, execution log, environment information, and packaged results within `results/week-9/will/keegan-detector-table-reproduction/`.

This task verified the reproducibility of the reported detector metrics using frozen prediction evidence. It did not independently reproduce model training, inference, or dataset construction.

## Next Steps

The next research phase will focus on completing the shared-noise correlation evaluation using the calibrated operating point.
Planned work includes,
- Record a separate, dated researcher acknowledgment of the selected σ = 0.15 operating point.
- Finalize the correlation experiment while preserving the selected noise magnitude across ρ = 0, 0.50, 0.90, and 1.00.
- Evaluate Single-Read, Majority-3, and Stored-Provisioned acquisition policies using matched simulated devices and trial conditions.
- Include the prespecified nominal-noise and common-mode controls.
- Implement and validate the final evaluation harness and qualify its larger resource requirements before scientific execution.
- Quantify the change in Majority-3 reliability benefit as correlation increases, using paired device-level uncertainty estimates.
- Complete an independent reproduction of a central results table with Keegan.
- Continue consolidating statistical findings, timing measurements, and research limitations for presentation for faculty review.

The proposed final study uses 120 independently simulated devices and 108,000 policy attempts, subject to final resource qualification and separate execution authorization.

**Week 9 concludes with a validated calibration experiment and a justified noise operating point. The next scientific objective is to determine how much of Majority-3's reconstruction advantage remains under correlated measurement noise.**

# Week 10, Calibration Analysis, Authentication Reconciliation, and Research Validation

## Shared-Noise Calibration Analysis and Operating-Point Justification

Following Dr. Garcia's Week 9 feedback, I conducted a more detailed analysis of the completed shared-noise PUF calibration experiment. The primary objective was to statistically justify the selected noise setting and explain the observed reliability improvement between Single-Read and Majority-3 acquisition policies.

- Reviewed the completed calibration dataset consisting of 24 simulated PUF devices, four noise settings (σ = 0.10, 0.15, 0.20, 0.25), and 1,920 matched trials.
- Compared reconstruction failure rates between Single-Read and Majority-3 acquisition across all four noise conditions.
- Investigated the 7.083-percentage-point improvement at σ = 0.15, where Single-Read experienced 49 reconstruction failures compared with 15 for Majority-3.
- Analyzed the statistical uncertainty using 10,000 paired bootstrap resamples with 24 whole-device clusters as the resampling units.
- Verified the descriptive 95% bootstrap confidence interval of [3.333, 11.250] percentage points for the observed improvement.
- Reviewed the pre-specified calibration selection criteria, including minimum reconstruction failure counts, reliability improvement, discordant pairs, device coverage, and statistical uncertainty.
- Confirmed that σ = 0.15 satisfied the selection criteria and was the lowest qualifying noise setting.
- Distinguished the completed independent-noise calibration from the future correlated-noise experiment, which requires fresh populations and separate authorization.
- Completed the formal calibration analysis document explaining the experimental methodology, statistical findings, operating-point selection, and limitations.

**Primary findings:**
- Selected operating point: **σ = 0.15**
- Single-Read reconstruction failure rate: **10.208%**
- Majority-3 reconstruction failure rate: **3.125%**
- Observed reliability improvement: **7.083 percentage points**
- Descriptive 95% bootstrap interval: **[3.333, 11.250] percentage points**

**Documentation:** `docs/week10/shared-noise-calibration-analysis.md`

## Reconstruction Classification and Authentication Outcome Reconciliation

Following the calibration analysis, I investigated all 3,840 authentication attempts to determine the mechanisms responsible for unsuccessful PUF credential reconstruction and verify how the authentication pipeline responded to these outcomes.

- Classified all recorded reconstruction attempts into four mutually exclusive categories:
  - Correct Credential (C): Successful recovery of the enrolled credential.
  - BCH Decoder Failure (D): Decoder unable to recover an acceptable candidate.
  - Invalid Format (I): Decoded credential failed formatting or padding requirements.
  - Incorrect Credential (W): Structurally valid credential that differed from enrollment.
- Reconciled the 471 unsuccessful reconstruction attempts without double-counting failures across authentication stages.
- Examined the BCH(63,36,t=5) reconstruction process and the distinction between successful decoding, padding validity, and credential correctness.
- Traced authentication outcomes through independent credential verification, admission authorization, HKDF session-key derivation, mutual confirmation, and authenticated sensor-window release.
- Determined that 467 unsuccessful reconstructions terminated before reaching the independent credential verifier.
- Investigated the four valid-format incorrect-credential events and confirmed that all four were explicitly rejected with `credential_mismatch`.
- Verified that none of the incorrect credentials resulted in admission authorization, session-key derivation, active session establishment, or authorized window release.
- Confirmed that all 3,369 correct reconstructions completed the recorded authentication pipeline and recording-callback delivery.
- Examined security invariants related to reconstruction failure isolation, independent credential verification, session authorization, and authenticated release.
- Distinguished observed authentication behavior from broader cryptographic security claims and clarified that the calibration did not exercise trained SNN inference.
- Completed a formal research document presenting the classification methodology, numerical reconciliation, authentication-stage behavior, and scientific conclusions.

**Reconciled reconstruction results:**

- Correct credential reconstructions: **3,369**
- BCH decoder failures: **458**
- Invalid credential format/padding: **9**
- Valid-format incorrect credentials: **4**
- Total authentication attempts: **3,840**
- Total unsuccessful reconstructions: **471**

**Primary findings:**

- **467** unsuccessful attempts terminated before independent verification.
- **4/4** incorrect credentials were explicitly rejected by the independent verifier.
- **3,369** successful authenticated recording deliveries were completed.
- **0** unauthorized releases were observed in the completed calibration.

**Documentation:** `docs/week10/calibration-outcome-reconciliation.md`

## Independent Detector-Table Reproduction Documentation and CITI Training

As part of the project's reproducibility requirements, I finalized the independent reviewer documentation for Keegan's detector-table reproduction. I also completed CITI Human Subjects Research training in preparation for the proposed Quest 3 human-participant study.

- Reviewed the previously completed detector-table reproduction and its preserved Windows PowerShell execution transcript.
- Verified the reported integrity of all 17 original reproduction-package files using SHA-256 comparisons.
- Reviewed the execution environment, including Windows PowerShell and Python 3.12.4.
- Confirmed the reproduction of logistic-regression and random-forest detector metrics across three fixed fits per detector family.
- Verified that both generated detector-result CSV files matched their original reference SHA-256 values.
- Completed the independent reviewer record documenting execution commands, working directory, verification results, file hashes, and reviewer attestation.
- Investigated Windows CRLF/LF line-ending differences affecting raw-byte file-integrity comparisons.
- Clarified that this reproduction recomputed metrics using saved prediction scores and frozen validation thresholds rather than retraining the detector models.
- Reviewed the reproduced detector performance relative to the project's recall and false-alert targets.
- Completed CITI Human Subjects Research training covering informed consent, participant confidentiality, privacy, research risks, vulnerable populations, and IRB regulations.
- Prepared the human-subjects training documentation for the team's research submission materials.

**Reproduced detector results:**

- Logistic Regression:
  - Medium/high anomaly recall: **82.848%**
  - Clean false-alert rate: **5.333%**
- Random Forest:
  - Medium/high anomaly recall: **87.953%**
  - Clean false-alert rate: **2.944%**

**Primary findings:**

- Both detector families successfully reproduced their saved reference metrics.
- Neither detector met the 90% medium/high recall target.
- Random Forest satisfied the 5% clean false-alert target, while Logistic Regression exceeded it.
- The independent reproduction verified saved-score metric calculations but did not independently reproduce model training, prediction generation, or the complete anomaly-detection pipeline.

**Documentation:** `week9-detector-table-review-notes.md`

## Calibration Freeze Readiness and Historical Evidence Provenance Investigation

To complete the remaining Week 10 calibration requirements, I investigated whether the selected noise setting and historical experimental evidence were ready for formal acknowledgment and future correlated-noise study planning. The investigation focused on the calibration's frozen configuration, historical source identities, validation receipts, and an unresolved SHA-256 discrepancy.

- Conducted a read-only audit of the completed calibration's selection records, execution authorization, source manifests, configuration identities, and validation receipts.
- Confirmed that σ = 0.15 was computationally selected under the prespecified calibration rules, but a separate formal acknowledgment remained incomplete.
- Reviewed the proposed future correlated-noise study requirements, including fresh population identities, fixed experimental conditions, statistical comparisons, and resource qualification.
- Investigated an unresolved historical SHA-256 mismatch involving the `pipeline_timing.py` source file.
- Compared the preserved source files against the original historical manifests and examined the effect of in-memory CRLF-to-LF line-ending normalization.
- Reviewed historical Git versions and frozen experimental source snapshots to determine whether the original recorded file identity could be recovered.
- Conducted an additional bounded search of historical workstation directories, project locations, backup locations, and archived research packages.
- Inspected five archived ZIP packages containing 54 file members without modifying or extracting their contents.
- Determined that none of the accessible historical copies reproduced the original recorded SHA-256 digest.
- Established that the original exact-byte source identity remains unrecovered, although the saved numerical calibration results remain internally consistent.
- Distinguished historical validation receipts from present exact-byte source-integrity verification.
- Confirmed that the current evidence discrepancies prevent the existing formal selection-acknowledgment workflow from completing successfully.
- Created a formal provenance-exception record documenting the discrepancy, attempted recovery methods, limitations, and decisions requiring Dr. Garcia's review.
- Preserved all historical calibration evidence, source files, manifests, and execution records without modification.

**Evidence integrity findings:**

- Historical bundle-manifest entries: **126**
- Exact raw-byte matches: **76**
- Additional matches after in-memory line-ending normalization: **49**
- Unresolved historical source mismatches: **1**
- Original recorded source identity: **Not recovered**

**Primary findings:**

- The numerical calibration results and selection of σ = 0.15 remain supported by the saved experimental evidence.
- The historical `pipeline_timing.py` byte identity could not be recovered from the accessible evidence.
- An unqualified exact-byte certification of the current historical bundle cannot be claimed.
- The formal calibration selection acknowledgment remains pending.
- The future correlated-noise experiment remains unauthorized and disabled.
- Dr. Garcia must review the provenance exception before determining the appropriate next steps.

**Documentation:** `docs/week10/calibration-provenance-exception.md`

## Findings, Limitations, and Conclusions

Week 10 focused on completing the statistical justification, authentication outcome reconciliation, independent reproduction documentation, and historical evidence validation associated with the completed shared-noise calibration.

- Established σ = 0.15 as the selected operating point using prespecified calibration criteria and whole-device bootstrap uncertainty analysis.
- Reconciled all 3,840 authentication attempts and identified the reconstruction mechanisms responsible for 471 unsuccessful attempts.
- Confirmed that all four observed incorrect credentials were independently rejected before session establishment and that no unauthorized releases were recorded.
- Finalized the independent detector-table reviewer documentation, including evidence-integrity checks, numerical comparisons, and reproducibility limitations.
- Completed CITI Human Subjects Research training for the proposed Quest 3 participant-data study.
- Investigated the unresolved historical source-integrity discrepancy and documented the unsuccessful recovery effort.
- Prepared a formal provenance-exception record for Dr. Garcia's review.

**Outstanding limitations:**

- The original exact-byte identity of `pipeline_timing.py` remains unrecovered.
- Formal calibration selection acknowledgment remains incomplete pending evidence disposition.
- The future correlated-noise evaluation requires a frozen study specification, resource qualification, and separate execution authorization.
- The completed calibration does not establish physical-PUF performance, trained SNN inference accuracy, or universal resistance to spoofing and replay attacks.

Overall, Week 10 completed the scientific analysis and documentation necessary to explain the calibration's statistical results, reconstruction outcomes, and authentication security boundaries. The remaining closeout requirement is Dr. Garcia's review of the unresolved historical provenance exception before the calibration acknowledgment and future experimental planning can proceed.

# Week 11, PUF Calibration Verification, Experimental Provenance, and Correlated-Noise Study Design

## Calibration Selection Criteria Verification

I revisited the completed Week 9 calibration to establish whether the operating-point selection criteria were preserved before experimental execution.

The investigation examined historical Git commits, frozen experiment specifications, configuration records, selection logic, and preserved calibration evidence.

The review confirmed that all seven qualification gates were defined before the recorded calibration execution. These requirements covered,
- Experimental coverage and correctness
- Baseline Single-Read failure-rate region
- Majority-3 failure-rate region
- Minimum reliability improvement
- Informative failure and discordance counts
- Statistical uncertainty requirements
- Device-level and group-level consistency

The selection procedure required choosing the **lowest measurement-noise magnitude satisfying all seven gates**, rather than choosing the condition with the largest observed improvement.

The calibration evaluated sigma = 0.10, 0.15, 0.20, and 0.25.

Sigma 0.10 failed several qualification requirements, while sigma = 0.15, 0.20, and 0.25 satisfied all seven. Therefore, the selected operating point of **sigma = 0.15** was consistent with the preserved selection methodology.

This investigation strengthened the justification for using sigma = 0.15 in the proposed final correlated-noise study.

## Reconstruction Reliability and Statistical Verification

The second investigation focused on the reconstruction failure-rate definition, matched acquisition methodology, and bootstrap confidence intervals.

I examined how the calibration classified unsuccessful reconstruction attempts and distinguished reconstruction reliability from downstream authentication outcomes.

The reconstruction failure rate includes three failure categories,
- **D:** BCH decoder failure
- **I:** Invalid decoded format or padding
- **W:** Valid-format but incorrect reconstructed credential

A correct enrolled credential reconstruction is classified as **C**.

The primary reconstruction metric is,
FRR = (D + I + W) / N

Across the completed calibration's 3,840 attempts, the recorded outcomes were,
| Reconstruction Outcome | Count |
|---|---:|
| Correct credential (C) | 3,369 |
| Decoder failure (D) | 458 |
| Invalid format (I) | 9 |
| Incorrect credential (W) | 4 |
| **Total** | **3,840** |

The investigation also verified that Single-Read and Majority-3 used an identical first PUF reading within each matched trial. Majority-3 performed two additional independent readings before voting.

The statistical analysis used 10,000 paired whole-device bootstrap resamples, preserving the observations associated with each sampled device.

### Selected Operating-Point Results

At sigma = 0.15,
| Metric | Single-Read | Majority-3 |
|---|---:|---:|
| Attempts | 480 | 480 |
| Reconstruction failures | 49 | 15 |
| FRR | 10.208% | 3.125% |

The absolute improvement was **7.083 percentage points**, with a descriptive 95% paired bootstrap confidence interval of **[3.333, 11.250] percentage points**.
These results support the observed reliability advantage of Majority-3 under independent simulated measurement noise.
The investigation also confirmed that reconstruction success is distinct from successful credential verification, session establishment, and authorized motion-window release.

## Historical Calibration Provenance Investigation

I continued investigating the historical `pipeline_timing.py` source-hash discrepancy identified during Week 10.
The earlier provenance investigation reported a mismatch between a recorded SHA-256 source identity and the source bytes available during that review.
During Week 11, the expected frozen source bytes were located within the successful calibration's preserved evidence. The inspected repository contained,
- **126/126 matching manifest entries**
- **116/116 matching frozen source entries**
- The expected recorded SHA-256 identity for `pipeline_timing.py`

This establishes current static agreement between the inspected preserved files and their recorded identities.
However, the matching source bytes do not explain why the earlier audit reported a mismatch or independently reconstruct its historical verification procedure.
The distinction is important,
- The successful calibration's current preserved source identities match their recorded hashes.
- The historical discrepancy and its audit history remain incompletely explained.
- No demonstrated effect on the recorded numerical selection of sigma = 0.15 was identified.
- Formal provenance disposition and calibration acknowledgment still require the appropriate review and validation.

The investigation therefore narrowed the provenance limitation without modifying or replacing the historical evidence.

## Final Correlated-Noise Study Design

Following the calibration investigations, I reviewed the prospective correlated-noise methodology and evaluated the requirements for the final study.
The primary research question is,
**How does the reliability advantage of Majority-3 reconstruction change when consecutive PUF measurements contain increasingly correlated noise?**

The proposed study retains the calibrated measurement-noise magnitude of sigma = 0.15 while varying the correlation parameter rho.

### Proposed Experimental Configuration

The final study is designed around,
- 120 persistent simulated devices organized into 20 groups of six
- 50 matched trials per device and condition
- Six experimental conditions
- Three credential-source policies
- 108,000 total planned authentication attempts

The three credential-source policies remain,
1. Single-Read PUF reconstruction
2. Majority-3 PUF reconstruction
3. Stored-Provisioned Credential control

The six conditions include four correlation levels at sigma = 0.15 (rho = 0, 0.50, 0.90, 1.00), a separate nominal sigma = 0.10 reference, and a common-mode cancellation control.
The study will evaluate whether Majority-3's ability to reduce reconstruction failures decreases as repeated measurements share more of their noise.

### Statistical Analysis

The proposed reliability benefit is defined as,
Delta(rho) = FRR_S(rho) - FRR_M(rho)

The attenuation in that benefit is,
A(rho) = Delta(0) - Delta(rho)

The principal proposed research measure is **A(0.90)**, representing the change in Majority-3's benefit between independent measurement noise and highly correlated noise.
The statistical plan includes 10,000 paired whole-device bootstrap resamples and a separate 10,000-resample group-level sensitivity analysis.
The final study will use fresh simulated-device populations and random-seed domains, ensuring the new correlation evaluation remains separate from the calibration used to select sigma = 0.15.

## Experimental Specification and Independent Review
I prepared the proposed final correlated-noise study specification to consolidate the mathematical model, experimental conditions, outcome definitions, statistical procedures, seed identities, reproducibility controls, and stopping rules.

The original five-condition methodology involved 90,000 planned authentication attempts. The revised proposal expands this to six conditions and 108,000 attempts to incorporate the selected operating point and the complete correlation sweep.

The specification also identifies the remaining technical requirements before execution, including,
- Final configuration and experimental planner
- Statistical analysis implementation
- Evidence validation and reproducibility controls
- Protected execution and authorization mechanisms
- Full-scale resource qualification
- Independent implementation review

### Independent Review Findings

The initial independent technical review found **one major documentation issue and four minor issues**, with no critical scientific error.

The findings involved,
- Explicit faculty disposition of the historical provenance exception
- Conditional interpretation of the noise variance and covariance equations
- Relative documentation links and repository references
- BER definitions and secondary statistical reporting
- Distinguishing scientific specifications from unimplemented execution requirements

The proposed document was revised to address these findings while preserving the original scientific design.
A follow-up independent review confirmed that **all five documentation findings were closed**, with no new material contradictions identified.
**Final review verdict: Ready for Faculty Review.**
This verdict establishes readiness for scientific discussion, not approval or authorization to execute the experiment.

**Primary documentation:** `docs/week11/week11-final-correlated-noise-study-specification-v1-proposed.md`

## Findings, Limitations, and Conclusions

The main accomplishment of Week 11 was establishing a more rigorous and reviewable foundation for the final correlated-noise experiment.

The calibration investigations supported the historical operating-point selection, clarified the reconstruction failure-rate methodology, verified the statistical analysis, and narrowed the outstanding source-provenance uncertainty.

The proposed experimental specification now defines the correlation conditions, matched acquisition policies, statistical comparisons, reproducibility requirements, and stopping rules for the future 108,000-attempt evaluation.

### Remaining Limitations
- The historical provenance exception still requires Dr. Garcia's documented disposition.
- The selected calibration operating point requires the applicable full-audit and researcher-acknowledgment procedures.
- The proposed study design has not yet been formally adopted or frozen.
- The final experimental implementation and full-scale resource qualification remain incomplete.
- No correlated-noise reliability outcomes have been generated from the proposed final study.
- The evaluation remains based on a simulated PUF rather than measured physical hardware characteristics.

Overall, Week 11 completed the methodological preparation and independent documentation review needed to present the final correlation-study proposal for faculty review.

## Next Steps

The immediate priority is to present the proposed study and outstanding decisions for faculty review.

Following faculty review, the next phase will involve,
- Finalizing the calibration-provenance disposition and required acknowledgment.
- Obtaining acceptance of the final study design and statistical reporting scope.
- Completing the final experimental configuration, trial planner, and analysis implementation.
- Validating the implementation and qualifying the execution environment.
- Freezing the approved source, configuration, analysis, and experimental identities.
- Obtaining separate authorization before conducting the full correlated-noise evaluation.

The final scientific objective remains determining how much of Majority-3's reliability advantage survives correlated PUF measurement noise.

# Week 12, Final Correlated-Noise Study Implementation and Execution Preparation

## Weekly Objective

The main objective of Week 12 was to transition the proposed final correlated-noise experiment from a reviewed scientific specification into a working, reproducible implementation.

Following the Week 11 methodology development, I focused on implementing the deterministic experimental planner, correlated-noise measurement model, statistical analysis, evidence reconciliation, durable recording, and guarded execution infrastructure.

The proposed final study contains,
- 120 simulated PUF devices organized into 20 groups of six
- 50 matched trials per device and condition
- Six experimental conditions
- Three credential-source policies
- 36,000 matched trial blocks
- **108,000 total planned authentication attempts**

All development and testing remained separate from the reserved final scientific experiment.

## Final Experimental Configuration and Deterministic Planning

Implemented the proposed final experimental configuration and deterministic trial planner.

The implementation includes,
- Six fixed experimental conditions covering rho = 0, 0.50, 0.90, and 1.00 at sigma = 0.15, plus nominal-noise and common-mode controls
- Versioned configuration and planning schemas
- Deterministic group, device, enrollment, trial, and attempt identities
- Separate random-seed domains for experimental measurements and statistical analysis
- Matched Single-Read, Majority-3, and Stored-Provisioned policies
- Preservation of the identical first PUF reading between Single-Read and Majority-3
- Complete measurement-noise identity sharing between the independent operating reference and common-mode control
- Deterministic policy ordering and trial-block scheduling

The planner successfully validated all 120 device identities, 36,000 matched trial blocks, and 108,000 unique planned attempts.

**Validation:** 14 focused planner tests passed.

## Correlated-Noise Measurement and Boundary Validation

Implemented a final-study measurement adapter using the existing simulated RO-PUF acquisition machinery.

The mathematical model preserves persistent manufacturing variation, shared oscillator-specific disturbances, and independent per-reading measurement noise.

Validated several important boundary conditions,
- At rho = 1, all three Majority-3 readings produce identical responses under the model
- Single-Read and Majority-3 therefore have identical effective reconstruction inputs at rho = 1
- The reliability improvement at rho = 1 is exactly zero, although both policies can still experience reconstruction failures
- Uniform common-mode frequency offsets of -1 and +1 cancel from the oscillator comparisons
- Floating-point rounding changes that affect oscillator ordering or equality are explicitly rejected
- Majority-3 performs three actual readings and one vote before a single BCH reconstruction

The implementation continues using 128 simulated oscillators, 64 adjacent comparisons, and BCH(63,36,t=5) reconstruction.

**Validation:** 119 focused measurement and reconstruction tests passed.

## Statistical Analysis and Reconstruction Reliability

Implemented the paired statistical analysis for the proposed final study.

The analysis separates reconstruction outcomes into four categories,
- **C:** Correct reconstructed credential
- **D:** BCH decoder failure
- **I:** Invalid format or padding
- **W:** Valid-format incorrect credential

Reconstruction false-rejection rate is calculated as,

`FRR = (D + I + W) / N`

The primary reliability comparison is,

`Delta(rho) = FRR_S(rho) - FRR_M(rho)`

The attenuation in Majority-3's reliability advantage is,

`A(rho) = Delta(0) - Delta(rho)`

The principal proposed comparison remains **A(0.90)**.

Implemented,
- Matched trial-level failure indicators
- Signed device-level reliability comparisons
- Both beneficial and harmful discordance counts
- 10,000-resample paired whole-device bootstrap confidence intervals
- Separate 10,000-resample whole-group sensitivity intervals
- Exact denominator and experiment-completeness validation
- Rejection of incomplete, duplicated, or mismatched experimental outcomes

Stored-Provisioned reconstruction metrics remain inapplicable rather than being reported as zero.

**Validation:** 33 focused statistical-analysis tests passed.

## Evidence Reconciliation and Protected Recording

Developed the experimental evidence-reconciliation layer to prevent invalid or incomplete records from entering the statistical analysis.

The implementation separates,
1. Planned experimental identities
2. Recorded execution evidence
3. Independently replayed reconstruction information
4. Verified outcomes passed to statistical analysis

Implemented checks for,
- Correct device, enrollment, trial, condition, and policy identities
- Measurement and reconstruction operation counts
- Shared first-reading and common-control relationships
- Actual BCH reconstruction replay
- C/D/I/W classification using trusted enrollment information
- Missing, duplicated, incomplete, and inconsistent attempts
- Evidence-content integrity and deterministic two-pass comparison

I also implemented a fixture-only durable evidence journal with append-only event records.

The journal enforces,

`Planned → Started → Completed or Fault`

It prevents automatic retries, rejects invalid state transitions, and preserves interrupted or uncertain execution evidence.

Additional development included,
- SHA-256-linked event records
- Atomic no-overwrite evidence publication
- Failure-injection and interruption recovery tests
- Separate checkpoint and source-custody interfaces
- Explicit restrictions against storing credential and session-key material in public journal records

The Windows implementation remains limited to fixture-level process durability. Power-loss durability and independently authenticated evidence custody have not yet been established.

## Guarded Execution Controller

Implemented a guarded controller that prevents experimental work from starting until the corresponding start event has been successfully published.

The controller was initially validated using artificial callbacks rather than actual PUF operations.

Testing demonstrated,
- Exactly one callback invocation after successful start publication
- No execution when the start-publication barrier fails
- Correct completion and terminal-fault recording
- No automatic retry following an interruption
- Preservation of incomplete evidence after publication failures
- Rejection of duplicated or out-of-order attempts
- Separation of successful callback execution from full experimental completion

**Validation:** 59 controller/evidence test executions, with 57 passing and two platform-dependent skips.

## Nonfinal End-to-End PUF Integration

The most important Week 12 implementation milestone thus far was connecting the experimental components into one functioning nonfinal simulation pathway.

I completed an isolated experiment involving,
- One simulated PUF device
- One matched trial per condition
- Six experimental conditions
- Three credential-source policies
- **18 total nonfinal authentication-source attempts**

The implementation performed actual simulated oscillator measurements, majority voting, BCH credential reconstruction, evidence recording, and deterministic source replay.

For each policy,
- **Single-Read:** One PUF reading and one BCH reconstruction
- **Majority-3:** Three PUF readings, one majority vote, and one BCH reconstruction
- **Stored-Provisioned:** One credential retrieval without PUF readings or BCH decoding

All 18 evidence records passed local reconciliation and independently regenerated source replay.

The tests also confirmed,
- Identical Single-Read and Majority-3 first readings
- Correct majority voting
- Identical readings at rho = 1
- Common-mode cancellation
- Correct C/D/I/W classification under controlled inputs
- Rejection of modified enrollment, measurement, or evidence records
- Correct interruption and stopping behavior
- No automatic replacement of failed attempts

The nonfinal pipeline does not execute downstream session authentication or trained SNN inference. Those outcomes remain separate from the verified reconstruction measurements.

**Validation:** 176 test executions, with 174 passing and two platform-dependent skips. This included all 29 new integration tests passing.

These tests demonstrate functional integration at a small simulated scale, not production-scale experimental readiness.

## Execution Readiness and Remaining Limitations

By the end of Week 12, the major scientific and statistical components were implemented and tested, and a complete nonfinal PUF measurement-to-replay pathway had executed successfully.

However, the proposed final 108,000-attempt experiment has **not been executed**.

Remaining requirements include,
- Full-scale resource qualification on the intended execution machine
- Resolving Windows filesystem-durability limitations or qualifying an alternative host
- Implementing production-capable protected enrollment and source custody
- Establishing independently retained and authenticated evidence provenance
- Integrating downstream credential verification, session admission, and protected-window processing into the final experimental controller
- Removing or bounding execution-scaling bottlenecks involving repeated journal inspection and evidence-file creation
- Verifying all required source files, dependencies, and runtime configuration
- Resolving the historical calibration-provenance exception and obtaining the applicable faculty decisions
- Freezing the scientific configuration, source revision, execution environment, and experimental plan
- Obtaining separate authorization before the final scientific execution

All reserved final-study devices, enrollment streams, measurement seeds, and bootstrap streams remained untouched.

The implementation continues to represent a simulated RO-PUF and a 32-bit pilot credential rather than a physical or production-strength authentication system.

## Findings, Limitations, and Conclusions

The primary accomplishment of Week 12 was progressing from scientific experiment design to a functioning, testable experimental implementation.

The deterministic planner, correlated-noise model, statistical estimators, reconciliation framework, durable evidence journal, and guarded controller now provide the technical foundation for the proposed study.

The successful 18-attempt nonfinal integration demonstrated that actual simulated PUF measurements can be reconstructed, recorded, and independently replayed while preserving the required correlation and acquisition-policy relationships.

The reported test counts represent overlapping validation checkpoints and should not be added together as independent tests.

No reliability attenuation results have been produced from the reserved 108,000-attempt final population.

## Next Steps

The immediate priority is to determine whether my local laptop can execute the complete correlated-noise study within acceptable processing, memory, disk, and durability limits.

Planned work includes,
- Perform bounded resource benchmarks using the existing nonfinal experimental pathway
- Identify scaling bottlenecks and determine the minimum necessary corrections
- Audit Git-tracked, untracked, and ignored execution dependencies
- Select and qualify the final execution environment
- Complete remaining protected-custody and downstream authentication integration
- Conduct independent technical review of the exact experimental implementation
- Freeze the final experimental source, configuration, and environment
- Execute the 108,000-attempt experiment following final authorization

## Continued Final Correlated-Noise Study Execution
Following the initial implementation and validation of the final correlated-noise experimental components, I continued developing the execution infrastructure needed to conduct the complete 108,000-attempt experiment.

The main objectives of this work were,
- Complete the integration of PUF reconstruction and downstream authentication
- Establish persistent and reproducible experimental evidence
- Determine the computational feasibility of the full experiment
- Resolve implementation and execution bottlenecks
- Establish an execution environment
- Prepare the experimental implementation and documentation for final review and freezing

### Complete Authentication Pipeline Integration
Extended the initial nonfinal PUF measurement and reconstruction experiment to include the complete Authentication-v2 pathway.

The integrated experimental pipeline now follows,

`Credential Acquisition → BCH Reconstruction (if applicable) → Independent Credential Verification → Admission Authorization → Mutual Session Establishment → Protected Sensor-Window Verification → Authorized Recording Callback`

Each experimental policy performs its own required credential-source operations,
- Single-Read performs one PUF measurement and one BCH reconstruction
- Majority-3 performs three PUF measurements, one bitwise majority vote, and one BCH reconstruction
- Stored-Provisioned performs one credential retrieval without PUF measurements, majority voting, or BCH reconstruction

All three policies use the same downstream credential-verification and authentication mechanisms.

The implementation preserves the distinction between,
- Correct credential reconstruction
- Valid-format credential generation
- Independent credential verification
- Admission authorization
- Successful session establishment
- Protected-window acceptance
- Authorized downstream release

An unsuccessful reconstruction remains a scientific observation rather than being replaced by another measurement or reconstruction attempt.

The downstream pathway uses recording consumers to validate the authorized release boundary rather than executing the trained SNN or anomaly-detection models.

### Persistent Experimental Evidence and Credential Custody

Implemented persistent experimental evidence and protected enrollment storage to support reproducibility throughout the complete experiment.
The implementation preserves,
- Device manufacturing characteristics and enrollment identities
- Reference PUF responses and BCH helper data
- Protected synthetic credential and verifier material
- Deterministic measurement identities
- Original Stored-Provisioned credential retrieval results
- Reconstruction and authentication outcomes
- Attempt-level execution records
- Source, configuration, and runtime identities

Experimental attempts are recorded using a segmented journal that preserves the required ordering between starting an attempt, performing the experimental operations, publishing evidence, and recording completion.

Each journal segment contains a maximum of 512 experimental attempts.

The complete 108,000-attempt experiment is therefore expected to contain,
- 211 journal segments
- 216,000 journal events
- Approximately 648,000 core experimental evidence files
- Additional enrollment, source, checkpoint, reconciliation, and execution records

The evidence framework prevents automatic retries, duplicated attempts, and replacement of incomplete or uncertain experimental records.

Two separate reconciliation processes independently regenerate the expected PUF measurements and reconstruction outcomes using the protected experimental inputs. Their verified populations must agree before the results can be accepted for final statistical analysis.

The protected storage is intended to support reproducible synthetic research. It does not establish production-grade hardware credential security.

## Final Experiment Computational Optimization

### Initial Resource and Scalability Investigation
Following the implementation of the persistent evidence framework, I investigated whether the complete experiment could be executed within practical resource limits on my desktop.

The profiling process examined,
- PUF measurement generation
- Majority-3 voting
- BCH reconstruction
- Authentication and protected-window processing
- Experimental evidence publication
- Journal inspection
- Source-integrity verification
- Checkpoint retention
- Evidence reconciliation
- Memory and storage consumption

The investigation identified repeated inspection of previously completed experimental evidence as a significant scalability bottleneck.

The original checkpoint implementation repeatedly inspected the entire completed experimental population whenever a new journal segment was completed.

As the number of completed attempts increased, the amount of previously inspected evidence that needed to be revisited also increased.

The original resource estimator projected approximately 11.94 days of execution for the complete experiment. Further investigation determined that this projection was affected by both genuine repeated-prefix inspection costs and overly conservative accounting of overlapping operations and process-startup costs.

### Incremental Checkpoint Optimization
Implemented an incremental checkpoint strategy to reduce repeated inspection of previously validated experimental evidence.

Rather than reopening and validating the entire completed population at each checkpoint, the optimized implementation independently validates newly completed journal segments and retains the previously verified segment identities.

The implementation also uses one persistent live retention process rather than repeatedly initializing a separate retention process at every checkpoint.

The optimization preserves,
- Exact experimental identities and trial ordering
- Independent validation of newly completed segments
- Authenticated checkpoint retention
- Source and runtime integrity checks
- Comprehensive terminal evidence verification
- Two complete reconciliation passes
- Final experimental population agreement

The projected checkpoint inspection workload for the complete experiment is,

| Metric | Original Implementation | Incremental Implementation |
|---|---:|---:|
| Planned experimental attempts | 108,000 | 108,000 |
| Journal segments | 211 | 211 |
| Checkpoint attempt visits per observer | 11,451,360 | 215,520 |

The incremental implementation reduces projected checkpoint coverage work by approximately **98.12%**, corresponding to **53.13 times fewer checkpoint attempt visits**.

This does not represent a measured 53.13-times improvement in overall execution speed. The complete experiment still requires actual acquisition, reconstruction, authentication, evidence publication, comprehensive terminal verification, and two full reconciliation passes.

An important tradeoff is that modification of previously validated historical evidence may not be detected until terminal verification or reconciliation rather than at the next checkpoint. This change in detection timing remains subject to technical review before final execution.

### Memory Optimization
During Windows execution qualification, I identified substantial memory consumption associated with the initialization of numerical-library dependencies.

The investigation demonstrated that limiting numerical-library threads reduced the memory required during experimental software initialization.

The selected process-local runtime settings are,

- `OPENBLAS_NUM_THREADS = 1`
- `OMP_NUM_THREADS = 1`
- `MKL_NUM_THREADS = 1`

The measured memory requirements during bounded scientific-engine import probes were,

| Configuration | Private Committed Memory |
|---|---:|
| Default numerical-library settings | 1,390,317,568 bytes |
| Single-thread numerical-library settings | 108,322,816 bytes |

This corresponds to an approximately **92.2% reduction in private committed memory during the measured import probes**.

These settings were subsequently used during the successful qualification experiments.

The numerical-library thread restrictions do not change the scientific experimental allocation, noise model, reconstruction methodology, or statistical analysis.

The matching verified experimental populations provide supporting evidence that the revised execution implementation preserves the tested scientific outcomes.

## Researcher-Controlled Windows Execution and Validation

### Execution Environment

Established a native Windows execution pathway that allows the researcher to independently initiate and supervise the experiment from an ordinary PowerShell terminal.

The intended execution environment uses,
- Windows 11
- Local NTFS filesystem
- Existing CPython 3.12.4 virtual environment
- Existing numerical and scientific dependencies
- Process-local numerical-library thread restrictions
- Native Windows process supervision and resource monitoring

The implementation includes exclusive execution ownership, synchronized file publication, resource-limit enforcement, process termination, and preservation of interrupted experimental evidence.

The proposed Windows durability policy establishes synchronized file contents and process-interruption handling. It does not establish physical power-loss durability or guaranteed NTFS directory-entry persistence.

### Implementation Corrections

Several execution issues were identified and corrected throughout the qualification process.

The corrections primarily involved,
- Child-process Python import initialization
- Windows virtual-environment process identification
- Supervisor and worker initialization ordering
- Source-integrity validation during checkpoint retention
- Supervisor diagnostic reporting
- Available system-memory pressure

These corrections addressed operational behavior rather than changing the experimental methodology.

Historical unsuccessful qualification attempts were retained separately from the accepted qualification evidence.

### Final Guarded Regression Validation

The latest validation completed the explicit guarded regression suite using the existing scientific Python environment.

| Validation Metric | Result |
|---|---:|
| Total guarded tests | 628 |
| Passed | 626 |
| Expected platform-dependent skips | 2 |
| Failures | 0 |
| Errors | 0 |
| Execution time | 242.188 seconds |

The skipped tests concern platform-specific symbolic-link availability and POSIX directory synchronization.

The validation included experimental planning contracts, measurement behavior, reconstruction, authentication, statistical analysis, evidence integrity, checkpoint retention, resource supervision, interruption handling, and execution restrictions.

The reported test counts from earlier development checkpoints overlap with the latest regression suite and should not be added together as independent tests.

### Integrated Nonfinal Qualification

On December 6, I successfully completed qualification of the current incremental execution implementation at both 18 and 180 experimental attempts.

The qualification experiments used isolated nonfinal experimental identities rather than the reserved final scientific population.

Both experiments exercised the actual PUF acquisition, reconstruction, authentication, evidence persistence, incremental checkpoint retention, and reconciliation pathways.

| Qualification Metric | 18-Attempt Experiment | 180-Attempt Experiment |
|---|---:|---:|
| Simulated devices | 1 | 1 |
| Experimental conditions | 6 | 6 |
| Matched trial blocks | 6 | 60 |
| Completed attempts | 18 | 180 |
| PUF readings | 24 | 240 |
| Majority-3 votes | 6 | 60 |
| BCH reconstructions | 12 | 120 |
| Stored credential retrievals | 6 | 60 |
| Journal events | 36 | 360 |
| Sealed journal segments | 2 | 3 |
| Checkpoint observations | 3 | 4 |
| Live retention processes | 1 | 1 |
| Separate reconciliation processes | 2 | 2 |
| Supervised execution time | 44.250 s | 99.515 s |
| Recorded execution faults | 0 | 0 |
| Nonfinal acceptance | Passed | Passed |

All recorded experimental operation counts matched the expected allocation.

Both reconciliation processes independently regenerated the required measurement and reconstruction operations and produced identical verified experimental populations.

The qualification evidence also demonstrated that duplicate execution requests were refused rather than overwriting previously completed experimental evidence.

**Qualification evidence:** `tmp/researcher-windows-qualification-007/`

### Experimental Reproducibility

Compared the verified experimental populations produced by the optimized incremental implementation against the populations generated by the earlier full-prefix implementation.

Both the 18-attempt and 180-attempt experimental populations matched their respective historical verified populations.

The 180-attempt verified population SHA-256 identity was,

`bf8515811e58a78e1a7e7c617fc08fb5729d6e6fbedab3bb104d26b5c3454c6f`

This identity was reproduced across the original full-prefix implementation, the corrected incremental development implementation, and the incremental qualification.

The matching populations support fixture-level scientific equivalence between the execution implementations.

These demonstrations validate software behavior, experimental operation accounting, and reproducibility at a bounded scale. They do not establish final correlated-noise reliability results or full-scale execution guarantees.

## Final Experiment Resource Characterization

### Complete Experimental Workload

The proposed final correlated-noise experiment retains the scientific design established during Week 11.

| Experimental Parameter | Planned Quantity |
|---|---:|
| Simulated PUF devices | 120 |
| Device groups | 20 |
| Experimental conditions | 6 |
| Trials per device per condition | 50 |
| Credential-source policies | 3 |
| Matched trial blocks | 36,000 |
| Total experimental attempts | 108,000 |
| Runtime PUF readings | 144,000 |
| Runtime BCH reconstructions | 72,000 |
| Majority-3 votes | 36,000 |
| Stored credential retrievals | 36,000 |
| Journal segments | 211 |
| Complete reconciliation passes | 2 |

The runtime operation counts exclude initial enrollment and subsequent reconciliation work.

Each complete reconciliation pass independently regenerates,
- 144,000 PUF readings
- 72,000 trial reconstruction operations
- 120 enrollment reference responses
- 120 BCH helper-data values
- 120 enrollment-check reconstruction operations

These reconciliation operations verify the recorded scientific population and are not additional experimental observations.

### Runtime and Storage Projections

Following the successful 180-attempt qualification, I generated an updated computational resource assessment using the measured incremental execution costs.

The updated resource projections are,

| Resource | Projected Requirement |
|---|---:|
| Unpadded execution estimate | 16.64 hours |
| Execution estimate with 2x headroom | 33.27 hours |
| Original planning allowance | 36 hours |
| Proposed total stopping limit | 48 hours |
| Approximate evidence files | 650,000 |
| Logical evidence storage | 4–6 GiB |
| Rounded file-data storage | 6–8 GiB |
| Additional filesystem metadata allowance | 2 GiB |

The estimates account for the experimental execution pathway, checkpoint processing, and both complete reconciliation passes.

Logical storage and rounded file-data storage describe different measurements of the same evidence and should not be added together.

The updated execution estimate is substantially more practical than the original repeated-prefix resource projection.

However, the estimates remain extrapolations from bounded qualification experiments rather than measured full-scale execution times.

The previously proposed 36-hour planning allowance also requires reconciliation with the updated resource estimate. Applying the original additional preparation, analysis, and uncertainty allowances to the updated doubled estimate produces approximately 42.27 hours, before accounting for potentially overlapping costs.

The proposed 48-hour total stopping limit remains unchanged pending resource-policy review.

### Full-Scale Artificial Metadata Characterization

I completed an additional resource characterization using artificial data structures representing the full 108,000-attempt experimental allocation.

The purpose was to determine whether the execution environment could construct, serialize, parse, authenticate, and compare full-size experimental metadata and reconciliation receipts without executing the reserved scientific experiment.

The characterization produced,

| Resource | Measured Requirement |
|---|---:|
| Artificial attempt identities | 108,000 |
| Complete experimental metadata | 214,251,064 bytes |
| Complete reconciliation receipt | 108,133,910 bytes |
| Peak process committed memory | 1,971,077,120 bytes |

Both artificial structures fit within the proposed serialization limits,
- Experimental metadata: 224 MiB
- Individual reconciliation receipt: 112 MiB

The characterization also confirmed refusal of oversized, truncated, malformed, nonfinite, incorrectly authenticated, and inconsistent-population evidence.

No reserved scientific measurements, reconstruction attempts, or bootstrap draws occurred during this characterization.

The results support the feasibility of processing full-scale experimental metadata within the proposed limits. They do not establish full-scale filesystem throughput, complete enrollment cost, cross-device BCH memory behavior, or long-duration execution stability.

### Remaining Host Resource Requirements

The proposed final resource policy includes,
- 6 GiB maximum individual process commit
- 13 GiB aggregate native Job Object commit
- 16 GiB available physical memory at admission
- 16 GiB available system commit at admission
- 8 GiB minimum runtime physical-memory headroom
- 3 GiB minimum runtime system-commit headroom
- 56 GiB available disk space at admission
- 16 GiB minimum runtime free disk space
- 18 GiB separate backup destination reserve

Following a desktop restart, the available host memory was measured as,
- Available physical memory: 16.88 GiB
- Available system commit: 10.96 GiB

The available physical memory satisfied the proposed admission requirement. However, available system commit remained below the proposed minimum.

The final host resource requirements therefore still require review and confirmation before scientific execution.

## Final Experiment Documentation and Repository Reconciliation

Following completion of the implementation, nonfinal qualification, and resource characterization, I consolidated the experimental documentation to prepare the project for final scientific review.

The documentation work focused on,
- Separating the scientific methodology from its software implementation
- Explaining the final experimental architecture and acquisition-policy integration
- Documenting persistent evidence and reproducibility mechanisms
- Consolidating the execution procedures
- Recording the latest qualification and resource characterization results
- Reconciling the Week 11 scientific specification with the completed implementation
- Distinguishing completed implementation work from outstanding release decisions
- Preserving scientific limitations and historical provenance matters

Created two primary Week 12 documents,
- [Final Experiment Implementation](../week12/final-experiment-implementation.md)
- [Final Experiment Execution](../week12/final-experiment-execution.md)

The implementation document explains the current experimental software architecture, integrated authentication pathway, evidence persistence, computational optimization, reproducibility, qualification results, and resource characterization.

The execution document establishes the proposed operational procedure for source and runtime freezing, experimental preparation, authorization, execution, resource monitoring, interruption handling, reconciliation, statistical analysis, and result preservation.

The existing Week 11 scientific specification remains the authoritative proposed definition of the experiment.

I also reconciled the relevant Week 11 documentation, updated repository documentation references, and relocated 14 historical engineering reports into `tmp/week12-engineering-reports/`.

The original engineering reports were retained as supporting local evidence rather than maintaining separate tracked documents for every individual implementation correction.

No scientific methodology, experimental allocation, noise configuration, seed roots, or statistical estimators were changed during the documentation reconciliation.

An important qualification consideration is that the Week 11 scientific specification was included in the exact source snapshot used during qualification-007. Updating its documentation changes the recorded snapshot identity even though the scientific implementation and runtime artifacts remain unchanged.

The retained qualification remains valid evidence for its original snapshot. Its applicability to the reconciled documentation must be established during final technical review.

## Experimental Provenance and Remaining Limitations
Two separate experimental provenance matters remain documented.

### Historical Calibration Provenance
The historical `pipeline_timing.py` source-byte discrepancy identified during the Week 10 calibration investigation remains subject to formal disposition.

The current preserved calibration evidence matches its recorded source and manifest identities, but the earlier discrepancy and historical audit procedure have not been conclusively reconstructed.

The existing recommendation remains conditional retention of sigma = 0.15 based on the saved calibration results and prespecified selection criteria.

A compatible full saved-evidence audit, documented faculty disposition, and separate researcher acknowledgment remain outstanding.

### Reserved Scheduling-Stream Deviation
During an earlier implementation-validation task, inherited experimental planning tests unintentionally regenerated reserved scheduling and common-mode offset metadata.
The exact number of partial random-stream draws could not be established.
The incident did not perform reserved scientific manufacturing, enrollment, credential generation, PUF acquisition, or final statistical bootstrap operations.
The affected test selection was stopped and subsequently replaced by explicit guarded regression execution that prevents the identified reserved-stream operations.
This incident qualifies earlier statements that all reserved random streams remained untouched. Subsequent successful guarded validation does not erase the historical deviation.
The reserved 108,000-attempt scientific experiment remains unexecuted.

### Remaining Experimental Limitations
- The PUF remains a simulated RO-PUF rather than a physical Quest 3 or FPGA PUF.
- Enrollment uses idealized noiseless reference responses.
- The 32-bit pilot credential does not provide production-grade cryptographic strength.
- The final correlated-noise experiment uses recording callbacks rather than trained SNN inference.
- The successful nonfinal experiments contain only one simulated device and do not establish final reconstruction reliability or correlation-dependent attenuation.
- Full-scale experimental runtime, filesystem throughput, and cross-device memory behavior remain unmeasured.
- Physical power-loss durability has not been established.
- Separate reconciliation processes do not establish independent administrative custody.
- Final scientific adoption, technical review, source/runtime freeze, and execution authorization remain outstanding.

## Continued Week 12 Findings and Conclusions
The main accomplishment of the continued Week 12 work was completing and qualifying the experimental software needed to conduct the proposed final correlated-noise study.

The major accomplishments include,
- Completed integration of the three credential-source policies with the Authentication-v2 pipeline.
- Implemented persistent experimental evidence and protected credential custody.
- Implemented incremental checkpoint verification while retaining comprehensive terminal verification and both complete reconciliation passes.
- Reduced projected checkpoint inspection work by approximately 98.12%.
- Reduced numerical-library initialization memory consumption through process-local thread restrictions.
- Completed 628 guarded regression tests, with 626 passing, two expected skips, and no failures or errors.
- Successfully completed 18-attempt and 180-attempt qualification experiments.
- Reproduced identical verified experimental populations across the original and optimized execution implementations.
- Established updated computational resource projections for the complete 108,000-attempt experiment.
- Successfully characterized full-scale artificial experimental metadata and reconciliation receipts.
- Consolidated the implementation and execution documentation in preparation for final review.

The general scientific implementation and validation infrastructure development are complete at the demonstrated nonfinal scale.

The next priority is to resolve the remaining scientific, provenance, resource, and execution requirements rather than continue expanding the validation infrastructure.

No final scientific conclusions regarding the effect of correlated noise on Majority-3 reconstruction reliability have been generated.

## Remaining Work Before Final Experiment Execution
The remaining work includes,
- Review and resolve the historical calibration-provenance exception.
- Complete the required saved calibration evidence audit and researcher acknowledgment.
- Obtain formal acceptance of the final correlated-noise experimental design and statistical reporting methodology.
- Review the historical reserved scheduling-stream deviation.
- Review and adopt the proposed Windows durability and incremental checkpoint policies.
- Finalize the computational resource requirements and execution schedule.
- Confirm sufficient host memory, system commit, disk capacity, and backup storage.
- Resolve the remaining administrative custody and evidence-access requirements.
- Complete independent technical review of the experimental implementation and qualification applicability.
- Freeze the accepted scientific specification, source, configuration, and runtime environment.
- Complete separately authorized experimental preparation and review of the actual prepared plan and enrollment identities.
- Obtain final execution authorization.
- Manually execute the complete 108,000-attempt correlated-noise experiment.
- Complete both reconciliation passes and verify final experimental acceptance.
- Calculate the final statistical estimates, confidence intervals, and sensitivity analyses.
- Interpret the scientific findings and prepare the final experimental report.

The primary research question remains,

**How much of Majority-3's reconstruction reliability advantage is retained when repeated PUF measurements experience increasingly correlated measurement noise?**

## Final Correlated-Noise Experiment Execution

Following Dr. Garcia's approval of the proposed scientific methodology, I completed the remaining experimental preparation, technical review, and execution authorization requirements on December 8.

The approved experimental design retains,

- 120 simulated PUF devices organized into 20 groups of six
- Six experimental conditions
- Three credential-source policies
- 36,000 matched trial blocks
- 108,000 total planned authentication attempts
- A(0.90) as the principal statistical contrast
- Paired whole-device bootstrap uncertainty analysis
- Separate whole-group sensitivity analysis

### Experiment Preparation and Operational Troubleshooting

Before initiating scientific execution, I encountered several operational issues associated with the Windows execution environment and experimental evidence requirements.

| Operational Issue | Resolution / Status |
|---|---|
| Insufficient system commit headroom | Resolved before execution |
| Incomplete supervisor exit-code documentation | Documented evidence limitation |
| Excessive filesystem permissions on protected artifacts | Corrected; historical access limitations retained |
| PowerShell ownership and evidence-verification failures | Addressed and verified |
| VS Code remaining open with extensions violating established access-control requirements | Corrected repository permissions and closed VS Code |
| Access-verification helper defect | Corrected in memory and successfully verified |

The recurring repository permission changes were attributed to a sandbox refresh initiated by the Codex extension within VS Code. I corrected the affected repository-root permissions and verified that the other 4,274 recorded security descriptors remained unchanged.

Following these corrections, the prepared-artifact review and resource admission requirements passed, allowing the authorized experiment to proceed.

### Initial Scientific Execution

I launched the first supervised final correlated-noise experiment on December 8 at approximately 10:36 PM EST.

The experiment terminated at 10:42:36 PM EST following an integrity fault during the second scientific attempt.

The recorded execution state was,

| Execution Metric | Recorded Value |
|---|---:|
| Planned experimental attempts | 108,000 |
| Recorded attempt starts | 2 |
| Recorded completed attempts | 1 |
| Recorded integrity faults | 1 |
| Completed journal segments | 0 |
| Supervised execution time | Approximately 379 seconds |
| Final experimental acceptance | Incomplete |

The first Majority-3 attempt completed, while the subsequent Stored-Provisioned attempt encountered an integrity fault.

The experiment terminated under the existing first-fault stopping procedure. No automatic resumption, retry, or replacement of experimental attempts occurred.

The incomplete execution is not eligible for final statistical analysis.

### Execution Failure Investigation

Following termination, I conducted a read-only investigation of the retained execution evidence and experimental source code.

The investigation included,

- Reviewing supervisor termination records
- Examining the recorded journal events and fault classification
- Reviewing resource-monitoring records
- Identifying the last successfully published experimental artifacts
- Examining operation counts associated with the failed attempt
- Tracing the Stored-Provisioned execution and credential-validation pathways
- Comparing fixture-specific implementation requirements with the final production execution pathway

The failed Stored-Provisioned attempt recorded,

- One stored-credential retrieval
- Zero PUF readings
- Zero BCH reconstructions
- Zero majority-voting operations
- One terminal integrity fault

The protected invocation record was successfully published. However, the corresponding protocol evidence and completed attempt record were not published.

No resource-limit violation was identified as the cause of termination.

### Identified Implementation Defect

The source-code investigation identified a fixture-to-production integration defect within the `_retrieval_outcome()` function in,

`src/python/puf_snn/experiments/shared_noise_final_nonfinal_integration_v1.py`

The function validates the stored credential's device and enrollment identities against hardcoded nonfinal fixture constants rather than the identities associated with the current experimental enrollment.

The existing comparison uses,

- `DEVICE`
- `ENROLLMENT`
- `enrollment.helper.config.version`

This creates a conflict when the function evaluates a correctly provisioned credential belonging to a final-study device with different device and enrollment identities.

The production execution pathway can consequently classify a valid stored credential as malformed, potentially triggering the `retrieval-outcome-conflict` integrity check.

This implementation defect is consistent with the observed execution failure and is considered its highly probable cause. Definitive runtime attribution remains unavailable because the original exception diagnostic was suppressed.

### Qualification and Diagnostic Limitations

The failure also identified limitations in the previous experimental qualification process.

The successful 18-attempt and 180-attempt nonfinal qualification experiments each used one simulated device. The fixture identities matched the hardcoded identities within the retrieval evaluator.

Increasing the number of attempts without introducing different device and enrollment identities therefore did not expose this implementation defect.

Additionally, the execution infrastructure suppressed the original exception diagnostic and retained only a general integrity-fault classification.

These findings establish three areas requiring corrective work,

- Fixture-specific dependencies within the production execution pathway
- Insufficient qualification coverage across different simulated device and enrollment identities
- Insufficient runtime exception diagnostics for determining the specific cause of unexpected termination

### Evidence Preservation

Following the execution failure, I preserved the original frozen candidate, incomplete experimental evidence, authorization records, and supporting operational documentation.

The preservation process included,

- Seven separate experimental and supporting artifact trees
- 2,259 archived files
- SHA-256 file-integrity verification
- File-length and directory-namespace verification
- Successful restoration and comparison against the original preserved artifacts

The original frozen candidate identity remains,

`a961869e62672a7dd326548fb95d51138e8f23ace1a0b10fc56902b0912d3cf9`

The incomplete execution remains preserved under,

`week9-shared-noise-final-v1-20261208-a961869e-01`

The investigation did not inspect protected scientific outcomes or regenerate reserved experimental streams.

The preserved evidence does not establish that no earlier unauthorized filesystem access occurred. This historical limitation remains documented.

## Proposed Corrective Implementation and Experiment Re-freezing

The next phase will focus on correcting the identified execution defect and strengthening qualification coverage without changing the approved scientific methodology.

### Proposed Implementation Correction

The proposed correction replaces the hardcoded fixture identities within the stored-credential retrieval evaluator with the current enrollment identities.

The corrected comparison will use,

- `enrollment.device_id`
- `enrollment.enrollment_id`
- `enrollment.helper.config.version`

This correction is intended to preserve the existing credential-integrity and identity-binding requirements while allowing the evaluator to operate across the complete final-study device population.

No existing authentication or integrity checks will be removed.

### Additional Qualification Requirements

Before re-freezing the experimental implementation, I plan to,

- Conduct a focused source-code audit for remaining fixture-specific dependencies within the production execution pathway
- Implement targeted regression tests using multiple isolated, nonreserved device and enrollment identities
- Validate correct and incorrect stored-credential identity bindings
- Exercise all three credential-source policies across multiple simulated devices
- Improve runtime fault diagnostics without exposing protected credential material or scientific outcomes
- Validate journal segment transitions and checkpoint retention
- Complete both reconciliation passes and experimental acceptance under isolated nonfinal conditions
- Review the applicability of previous qualification evidence to the corrected implementation
- Reassess the computational and operational execution requirements

Future supervised execution will use standalone PowerShell terminals with VS Code and interfering extensions closed to prevent recurrence of the identified filesystem permission changes.

### Experimental Re-freezing and Replacement Execution

Following successful corrective implementation and qualification, I plan to,

- Document all source-code changes and their technical justification
- Verify that the approved scientific methodology remains unchanged
- Obtain the appropriate faculty disposition regarding the incomplete execution and reuse of reserved experimental streams
- Re-freeze the corrected source and runtime environment under a new candidate identity
- Complete the affected technical and prepared-artifact reviews
- Obtain separate execution authorization
- Launch a replacement experiment under a new run identity and single-use execution permit

The original incomplete experiment and frozen candidate will remain preserved as historical evidence.

No changes are currently proposed to,
- Experimental conditions
- Simulated PUF model
- Credential reconstruction methodology
- Authentication protocol
- Experimental allocation
- Statistical endpoints
- Seed policy
- Statistical analysis
- Experimental stopping rules

## Findings, Limitations, and Conclusions

The first final correlated-noise experiment successfully progressed through scientific approval, experimental preparation, technical review, execution authorization, and supervised initialization.

However, the experiment terminated during its second scientific attempt due to a recorded integrity fault within the Stored-Provisioned control pathway.

The subsequent investigation identified a fixture-to-production integration defect as the highly probable cause of termination. Additional qualification and diagnostic limitations were also identified.

The primary accomplishments from the execution and investigation include,
- Successfully prepared the complete 108,000-attempt experimental allocation
- Resolved the identified pre-execution operational blockers
- Observed first-fault termination without automatic resumption or retry
- Preserved and verified 2,259 experimental and supporting evidence files
- Identified a concrete implementation defect within the stored-credential validation pathway
- Established a proposed corrective implementation and regression qualification approach

The execution failure does not establish a defect in the approved correlated-noise scientific methodology. However, successful qualification of the corrected implementation remains necessary before another final experiment can be conducted.

The previously completed calibration results remain separate from the incomplete final experiment.

No final scientific conclusions regarding the effect of correlated noise on Majority-3 reconstruction reliability have been generated.

The primary research question remains,

**How much of Majority-3's reconstruction reliability advantage is retained when repeated PUF measurements experience increasingly correlated measurement noise?**

# Hours and Work:

# Tuesday September, 9

## 11:07am - 4:34pm (5.45 Hours)

- Continued RO-PUF simulation development
- Implemented device model:
  - Persistent manufacturuing variation
  - Fixed device RO characteristics across measurements that are repeated
  - Configurable noise measurements with each PUF readings
- Implemented the RO-PUF response generation:
  - RO frequency calculation
  - Implemented adjacent oscillator pairing
  - 64 Bit response generation from 128 ROs
- Added an enrollement reference generation so noisy readings can be compared to a stored baseline
- Implemented PUF evaluation metrics
  - Bit error rate (BER)
  - Reliability
  - Device uniqueness
  - Uniformity of response
  - Hamming distance calculations
- Built baseline experiment pipeline
  - Multiple simulated devices
  - Enroll each device
  - Perform repeated PUF readings
  - Calculate and save experiment results
- Added plots to the results section using matplotlib
  - Same device, hamming distance
  - BER vs measured noise
  - Uniformity across devices
- Reviewed results and validated design
- Tested reproducibility with the random seed generation

# Wednesday September, 10

## 4:28pm - 7:16pm (2.80 Hours)

- Created PowerShell script, 'run_simulation.ps1' that runs a script to run simulation after setup.
- Created step by step instructions on how to run the PUF simulator
- Explained the overview of the simulator and how it works
- Integrated my design into Keegan's created repository
- Had to fix path/directory issues within the new shared repo
- Tested the simulation in a different environment from start to finish to validate the design
- Validated that the simulation reproduces the same results with the same configuration and seed.

## 8:43pm - 9:59pm (1.27 Hours)

- Worked on slideshow:
  - Updated existing slides towards Dr. Garcia's feedback
  - Narrowed scope of the project
  - Updated deliverables to have more detail
  - Showed a clear seperation in work between Keegan and I

# Thursday September, 11

## 12:02am - 12:36am (0.57 Hours)

- Finalized slideshow, and prepared for presenting in meeting
- Added speaker notes to ensure I hit the correct topics in the presentation
- Added my week 2 progress into the slideshow

## 1:00pm - 2:12pm (1.20 Hours)

- Weekly team meeting:
  - Listened to Amruth's presentation on the work he did for Zeeshawn
  - Listened to Ayush's presentation on the work he did for Sadman
  - Presented with Keegan our week 1 and week 2 progress
  - Answered PUF related questions

## 4:12pm - 5:18pm (1.10 Hours)

- Cleaned up literature landscape comparison matrix
- Added information to literature-review markdown including:
  - Review method
  - Research gap
  - Technical contribution
- Added information to puf-auth-design markdown including:
  - Description of design
  - How to run the simulator
  - Results and Reproducibility section
- Organized a few more files into the repository to maintain cleanliness and organization

# Monday September, 14

## 8:46pm - 10:19pm (1.55 Hours)

- Measured and sorted the baseline layer 1 PUF simulator
- Created a spreadsheet, layer1baseline.csv
- Used it to sort statistics of the PUF simulator before reconstruction
- I ran 20 simulations with different seeds and logged:
  - Seed
  - Raw BER
  - Reliability
  - Uniqueness
  - Uniformity
- Then I found the mean, standard deviation, min, and max for each metric

# Tuesday September, 15

## 5:16pm - 6:52pm (1.60 Hours)

- Organized Week 2 evidence of the design based off of Dr. Garcia's feedback:
  - Repo/commit
  - Highlighted in research log where to find the commands
  - Highlighted in research log how to configure
  - Explained how my pairing produced 64-Bit response
- Added a deep analysis of why I picked adjacent pairing and the other options I could have chosen.

# Wednesday September, 16

## 8:31pm - 11:59pm (3.47 Hours)

- Corrected week 2 baseline dataset so that all 20 simulations used 6 devices
- Recalculated layer 1 baseline stats under that corrected dataset
- Established corrected mean raw BER of 3.207552%
- Documented formal definitions for BER, reliability, uniqueness, and uniformity
- Documented enrollment response method and its limitations
- Analyzed all three plots and explained in depth each of them and what they mean
- Analyzed response-bit bias across 120 enrollment responses
- Analyzed response-bit instability across 12,000 noisy PUF readings
- Validated per-bit flip-rate calculations against the raw BER

# Thursday September, 17

## 12:00am - 1:12am (1.20 Hours)

- Identified the most and least stable response bit positions
- Generated those response bit plots
- Tested the sensitivity of the metrics when changing the manufacturing variation with noise fixed
- Documented the limitations of the of the current PUF design
- Created the layer 2 credential-reconstruction design memo

## 1:51 - 4:32am (2.68 Hours)

- Selected a 32 Bit pilot reconstructed credential target
- Proposed a BCH(63,36,t=5) code offset
- Justified the BCH candidate using the measured 64 Bit response length and BER
- Estimated expected error count
- Defined false-rejection rate
- Defined reconstruction success and failure conditions
- Explained the outputs of reconstruction outputs
- Defined what material will be stored
- Explained how to transistion into layer 3, once reconstruction is finalized
- Added my Week 3 work into Keegan and I's presentation

# 1:04pm - 1:50pm (0.77 Hours)

- Weekly meeting
  - Listened to Zane's presentation on Kirchhoff Law Johnson Noise Key exchange systems
  - Listened to Shreyas's presentation on digital twins
- Listened to presentation feedback to try and improve upon my own presentations

# Friday September, 18

## 2:00pm - 2:18pm (0.30 Hours)

- Senior Design PUF Consultation
  - Met with a senior design student, Jayden Jones, who is working on FPGA-based PUF application
  - Discussed my simulated PUF architecture
    - Ring oscillators
    - Adjacent Pairing
    - Baseline configuration
    - Weak PUF design
  - Explained how to evaluate PUF effectiveness
  - Explained in depth 6 metrics:
    - Bit error rate
    - Reliability
    - Uniqueness
    - Uniformity
    - Response bit bias
    - Per Bit stability
  - The discussion was mainly focused on how to test and characterize PUF responses
  - Topics brought up in discussion that were beyond my current design
    - FPGA implementation of PUF (Out of scope)
    - FPGA enrollment process (Out of scope)
    - Authentication process and design (Not currently implemented)
    - Strong PUF design (Out of scope)
  - Jayden indicated that major gaps in his research were about statistics and effictiveness testing and that my testing model was very useful for his team's design

# Monday September, 21

## 9:22pm - 11:47pm (2.42 Hours)

- Began implementing layer 2 reconstruction
- Defined the code-offset construction using the 64 bit simulated PUF response
  - Fixed 63 bit subset for BCH(63, 36, t = 5)
- Defined the 32 bit pilot credential with four padding bits with seperate enrollment behavior from reconstruction
- Developed the Layer 2 outcomes,
  - Successful reconstruction
  - Decoder failure
  - Invalid padding
  - Valid format miscorrection

# Tuesday September, 22

## 1:04pm - 4:17pm (3.22 Hours)

- Continued implementation for layer 2
- Completed the main enrollment and reconstruction flow:
  - Helper data generation
  - BCH decoding
  - Credential recovery
  - Structured reconstruction results
- Reviewed reconstruction behavior around the BCH correction limit and comfirmed that response outside the t=5 scope may fail or produce invalid padding
- Reviewed and elevated noise layer 2 results to understand the impact of noise
- Layer 2 experiment results,
  - 12,000 reconstruction attempts
  - 11,805 correct reconstructions
  - 195 failures
  - Success rate: 98.375%
  - FRR: 1.625%
  - Breakdown of failures,
    - 186 Decoder failures
    - 7 invalid-padding results
    - 2 valid format wrong credentials

## 5:48pm - 7:45pm (1.95 Hours)

- Finalized layer 2
- Began implementation for a basic layer 3 design
- Defined the session establishment flow using,
  - Reconstructed credential
  - Fresh client/server nonces
  - Transcript
  - HKDF-SHA256 session key derivation
  - Mutual key comfirmation
- Defined the security boundary so that a valid but incorrect Layer 2 credential cannot create an authenticated session
- Began defining the canonical authenticated sensor window format
- Replaced the earlier decimal-serialization concept with an exact binary32/fixed-width representation to support Python/C# authentication

## 10:37pm - 11:59pm (1.37 Hours)

- Continued implementation for layer 3
- Developed the sender flow for,
  - Canonical window serialization
  - Sequence assignment
  - HMAC-SHA256 generation
  - Authenticated transport envelopes
- Developed the verifier flow for,
  - Parsing
  - Session lookup
  - HMAC Verification
  - Device and session binding
  - Quality checks
  - Strict replay and sequence enforcement
- Added session lifecycle behavior such as
  - Active
  - Closed
  - Expired
  - Failed
  - Replacement
  - TTL
  - Maximum window handling
- Added verifier audit behavior and began validating that rejected messages cannot modify trusted replay state or reach the accepted boundary

# Wednesday September, 23

## 12:00am - 12:36am (0.60 Hours)

- Continued layer 3 implemenation
- Finalized the authentication design
- Completed session establishment
- Finalized wire protocol 2.0 for binary window authentication
- Completed sender-side behavior for,
  - Device/session binding
  - Sequence assignment
  - Binary window serialization
  - HMAC-SHA-256 generation
- Completed verifier side behavior for,
  - HMAC verification
  - Session validation
  - Tracking quality checks
  - Replay and sequence enforcement
  - Accepted and rejection handling
- Finalized accepted-payload release so only successfully authenticated windows are able to continue towards inference
- Added layer 3 latency and audit measurements

## 3:46pm - 6:22pm (2.60 Hours)

- Added Tier 1 authentication attack implementation
- Implemented the primary Tier 1 Attacks,
  - Same session replay
  - Prior session replay
  - Cross device subsitution
  - Payload modification
  - Protected metadata modification
- Added supporting cross-session substitution testing
- Added legitimate control trials to verify that vlaid traffic is still being accepted

## 9:30pm - 11:59pm (2.48 Hours)

- Continued Tier 1 attack implementation
- Added expected rejection reason checks for each attack type
- Added checks that rejected traffic doesn't
  - Advance trusted sequence state
  - Change accepted window state
  - Modify trusted session state
  - Reach the accepted payload call back
- Added Tier 1 experiment configuration and attack planning
- Structured the Tier 1 experiment so that the results can be analyzed seperatly from the Layer 3 demonstration
- Began polishing research log/documentation of this week's progress

# Thursday September, 24

## 12:00am - 1:03am (1.05 Hours)

- Continued polishing research log/documentation of layer 2, 3, and tier 1 attacks
- Updated slideshow for this week

## 1:00pm - 2:10pm (1.17 Hours)

- Weekly meeting
- Listened to Yahia's presentation on credential coursework design
- Listened to Warren's presentation on moving target IPv6 defense in industrial control systems

# Tuesday September, 29

## 12:15pm - 3:51pm (3.60 Hours)

Audited the preserved Tier 1 authentication experiment

- Formally analyzed the Tier 1 results,
  - Same-session replay
  - Prior-session replay
  - Cross-device substitution
  - Payload modification
  - Protected-metadata modification
  - Legitimate controls
    Verified attack rejection reasons, state-safety behavior, and payload-release behavior
- Reviewed Tier 1 authentication latency results
- Began formalizing the Layer 2 reconstruction experiment,
  - Frozen BCH(63,36,t=5) baseline
  - Formal simulation cohort
  - Noise-sweep conditions
  - Reconstruction metrics and statistical method
- Completed the formal Layer 2 experiment preflight
- Verified the 20-seed, 120-device input cohort

## 10:34pm - 11:59pm (1.42 Hours)

Verified protected reconstruction source hashes

- Ran reconstruction and experiment test suites:
  - 50 reconstruction tests passed
  - 22 experiment tests passed

# Wednesday September, 30

## 12:00am - 12:24am (0.40 Hours)

- Executed the formal Layer 2 reconstruction experiment
- Generated the 84,000-attempt nominal and noise-sweep evidence

## 1:12pm - 2:29pm (1.28 Hours)

- Analyzed the formal Layer 2 reconstruction results
- Recorded:
  - 98.375% nominal reconstruction success
  - 1.625% nominal FRR
  - 186 decoder failures
  - 7 invalid-padding outcomes
  - 2 nominal miscorrections
- Analyzed the six-point measurement-noise sweep
- Identified 430 total valid-format wrong-credential miscorrections
- Confirmed all 56,142 observed attempts with five or fewer selected-bit errors reconstructed correctly
- Designed the independent pre-HKDF credential verifier
- Compared public-hash, keyed-HMAC, encrypted-reference, and direct-comparison approaches
- Selected a keyed HMAC-SHA-256 verifier with an independent 32-byte verifier key

## 5:06pm - 5:49pm (0.72 Hours)

- Implemented the standalone credential-verifier primitive
- Added verifier records, key-provider behavior, binding validation, and fail-closed result categories
- Added 48 credential-verifier unit tests
- Validated the complete authentication test suite after the standalone verifier implementation
- Began integrating credential admission into Layer 3 before HKDF

## 11:13pm - 11:59pm (0.77 Hours)

- Completed pre-HKDF credential-verifier session integration
- Added local admission authorization between credential verification and session establishment
- Added receiver-side authorization checks before HKDF
- Verified rejected credentials produce:
  - No P3RQ
  - No receiver pending session
  - Zero sender HKDF
  - Zero receiver HKDF
  - No confirmation
  - No new session
- Added and ran credential-admission integration tests

# Thursday October, 1

## 12:00am - 1:49am (1.82 Hours)

- Verified both saved nominal miscorrection regressions are rejected before HKDF
- Ran the formal credential-verifier evaluation using saved Layer 2 evidence
- Evaluated all 56,142 correct valid-format candidates and all 430 miscorrections
- Confirmed 430/430 miscorrections were rejected before HKDF
- Measured credential-verifier latency
- Cleaned up Week 5 markdown documents
- Updated research log and hours
- Updated slideshow with Week 5 results

## 1:00pm - 2:07pm (1.12 Hours)

- Weekly Meeting
- Listened to Sadman's presentation on VR problem solving assesment
- Listened to Devon's presentation on cyber camp
- Listened to Colin and Grace's presentation on VSGC Biometric Dual-Authentication project

# Friday October, 2

## 1:45pm - 2:36pm (0.85 Hours)

- Second Senior Design PUF Consultation
- Met with entire senior design group this time
- Gave informal presentation on the following,
  - Layer 1 implementation
  - Layer 1 experiments
  - Layer 1 analysis
  - Layer 2 reconstruction design
  - Layer 2 implementation of reconstruction
  - Layer 2 experiment
  - Layer 2 analysis
- Original presentation took around 15-20 minutes
- Spent the rest of the time answering design questions
- Helped them understand many of the decsions we have had to make such as,
  - Weak vs strong PUF design
  - Ring oscillator pairing scheme
  - Layer 1 vs Layer 2 enrollment process
  - Reconstruction design,
    - BCH (63, 36, t = 5)
    - Physical (FPGA) BCH message enrollment vs idealized software enrollment
    - Using credential for session key derviation NOT the 64 bit PUF response
- Listened to feedback on presentation, if order and delivery method was effective
- Updated my delivery plan for next presentation

# Monday October, 5

## 7:04pm - 9:41pm (2.62 Hours)

- Began formalizing the Authentication-v2 protocol specification
- Reviewed the current implementation and organized the protocol into its major stages
- Documented the complete authentication architecture:
  - Simulated PUF credential reconstruction
  - Independent pre-HKDF credential verification
  - Local admission authorization
  - Authenticated session establishment
  - HMAC-protected Wire2 sensor windows
  - Authenticated SNN inference gating
- Documented the system's trust boundaries and component responsibilities
- Reviewed credential storage, verifier records, and session-key custody
- Documented exact handshake behavior and cryptographic key derivation
- Distinguished implemented security mechanisms from limitations of the research prototype

## 11:34pm - 11:59pm (0.42 Hours)

- Continued Authentication-v2 technical documentation
- Documented session lifecycle, message verification, and replay protection
- Added exact protocol parameters and implementation references
- Reviewed the accepted-window release mechanism and inference boundary

# Tuesday October, 6

## 12:00am - 12:32am (0.53 Hours)

- Completed the Authentication-v2 specification review and cleanup
- Reorganized the document for improved readability
- Preserved exact handshake formats, cryptographic formulas, and verification requirements
- Consolidated protocol limitations and future research directions
- Finalized the Authentication-v2 Protocol and Trust Specification

## 11:32am - 1:33pm (2.02 Hours)

- Began implementation and evaluation of reconstruction alternatives
- Reviewed the existing BCH(63,36,t=5) reconstruction baseline
- Developed two alternative reconstruction approaches:
  - Temporal majority voting using three or five noisy PUF readings
  - Stronger BCH(63,30,t=6) error correction
- Implemented majority-voting logic and the experimental stronger-BCH adapter
- Defined the comparison methodology for reconstruction FRR, BER, and latency
- Preserved the existing Authentication-v2 reconstruction implementation without modification

## 3:00pm - 6:12pm (3.20 Hours)

- Continued reconstruction-alternatives testing and formal evaluation
- Validated BCH correction behavior and majority-voting implementation
- Executed and reviewed the 48,000-attempt formal reconstruction experiment
- Analyzed reconstruction results:
  - Baseline nominal FRR: 0.9833%
  - Majority-3 nominal FRR: 0.1000%
  - Majority-5 nominal FRR: 0.0000% observed
  - Stronger BCH nominal FRR: 0.2500%
- Compared reconstruction latency and credential-length tradeoffs
- Identified majority-3 as the leading candidate for further investigation
- Transitioned to planning the expanded Authentication-v2 Tier-1 experiment
- Reviewed the previous Tier-1 attack categories and current protocol changes
- Began defining expanded attack populations and validation requirements

## 9:05pm - 11:57pm (2.87 Hours)

- Continued developing the Tier-1 v2 experimental framework
- Expanded the five primary attack categories:
  - Same-session replay
  - Prior-session and expired-session replay
  - Cross-device substitution
  - Motion-payload modification
  - Protected-metadata modification
- Increased the planned attack populations to 1,200 attempts per category
- Added legitimate authentication controls
- Developed protocol-state and parser-negative testing scenarios
- Began implementing deterministic trial planning and attack-generation logic
- Added receiver-state preservation and recovery requirements
- Designed the experiment to measure actual inference callback invocation

# Wednesday October, 7

## 4:11pm - 5:34pm (1.38 Hours)

- Continued implementation of the Tier-1 v2 experiment harness
- Completed attack-generation and protocol-state testing functionality
- Integrated the five primary attack categories into the experiment runner
- Added eight state-machine negative-case groups
- Added 28 parser-boundary negative cases
- Implemented tracking for authentication decisions and expected rejection reasons
- Added checks that rejected traffic does not advance trusted sequence state

## 7:02pm - 8:06pm (1.07 Hours)

- Continued Tier-1 v2 implementation and automated testing
- Integrated the existing Authentication-v2 sender and verifier APIs
- Added legitimate recovery operations after rejected attack submissions
- Added instrumentation for:
  - Authenticated-window release
  - Preprocessing
  - SNN motion inference
  - Anomaly-detector inference
- Verified that rejected messages cannot create unauthorized inference invocations
- Reviewed the experiment's configuration and evidence schemas

## 8:24pm - 9:32pm (1.13 Hours)

- Performed real-artifact validation for the Tier-1 v2 experiment
- Restored and verified the frozen dataset and model artifacts
- Successfully loaded the selected frozen SNN and anomaly-detector models
- Completed targeted automated testing:
  - 126 tests passed
  - Zero failures or errors
- Executed the nonformal real-artifact feasibility experiment:
  - 75 scenarios
  - 360 operation rows
  - 120 accepted windows processed through inference
  - 70 rejected windows blocked from inference
- Verified that all 30 evidence reconciliation checks passed

## 11:01pm - 11:59pm (0.97 Hours)

- Completed Tier-1 v2 implementation validation and local review
- Compiled the complete formal experiment trial plan
- Verified the planned 9,960 scored/control/negative submissions
- Reviewed experiment reproducibility and evidence requirements
- Verified attack coverage, state-machine scenarios, and parser-negative cases
- Documented completed nonformal validation results
- Reviewed remaining formal-execution requirements:
  - Clean committed source revision
  - Source manifest and integrity verification
  - Frozen configuration and trial-plan provenance
  - Formal results directory and evidence reconciliation
- Updated the Tier-1 v2 experiment documentation
- Prepared the experiment for the formal execution stage

# Thursday October, 8

## 12:00am - 2:39am (2.65 Hours)

- Finalized the Tier-1 v2 formal experiment execution environment,
  - Verified the restored original experiment plan and supporting documentation
  - Prepared the clean isolated source snapshot and execution provenance
  - Resolved formal source manifest and configuration requirements
  - Verified all 185 source files and 66 frozen artifacts
  - Completed formal preflight and 428 passing regression tests
- Executed the full Authentication-v2 Tier-1 formal experiment,
  - 9,840 measured scenarios
  - 66,920 measured operation rows
  - 20 separate warmup scenarios
  - Five primary attacks with 1,200 attempts each
  - 1,200 legitimate controls
  - 1,080 protocol-state negatives and 1,680 parser negatives
- Analyzed the formal authentication results,
  - All 6,000 primary attacks rejected
  - All 1,200 legitimate controls accepted
  - All 2,760 protocol-state and parser negatives rejected
  - Zero unexpected receiver-state or authentication violations
  - All 10,200 recovery windows and 1,040 recovery handshakes successful
- Verified authenticated inference gating with the real frozen models,
  - 34,920 accepted windows processed through all four inference boundaries
  - 8,520 rejected windows blocked from downstream inference
  - Zero unauthorized preprocessing, SNN, or anomaly-detector invocations
- Completed formal evidence verification and statistical analysis,
  - 31/31 reconciliation checks passed
  - Independent raw-evidence verification completed
  - Calculated attack acceptance rates and 95% confidence intervals
  - Analyzed native authentication and receiver-processing latency
  - Preserved source manifests, artifact hashes, and recoverable execution-source bundle
- Finalized the Tier-1 v2 research report,
  - Completed Experimental Results and Security Analysis
  - Documented statistical limitations and security implications
  - Completed Conclusions, Recommendations, and Reproducibility sections
  - Updated the Week 6 research log with verified formal results
- Updated slideshow and finalized hours for Week 6

## 1:00pm - 1:47pm (0.78 Hours)
- Weekly meeting
- Listened to Amruth and Sriram's Presentation

# Monday October, 12

## 1:15pm - 2:24pm (1.15 Hours)
- Implemented Majority-3 acquisition within the Authentication-v2 pipeline,
  - Added three fresh simulated PUF readings
  - Implemented bitwise majority voting before BCH reconstruction
  - Preserved single-read acquisition as the default
  - Preserved the existing credential verification, HKDF, session authentication, and inference-release behavior
## 9:10pm - 11:59pm (2.82 Hours)
- Validated the Majority-3 integration,
  - 419 automated tests passed
  - Verified acquisition counts, reconstruction, handshake compatibility, and failure handling
  - Verified that failed reconstruction cannot authorize downstream inference
- Developed the correlated-noise simulation model,
  - Added independent per-reading and shared per-attempt disturbances
  - Preserved marginal noise variance while varying temporal correlation
  - Implemented deterministic seed derivation and matched reading streams
  - Added common-mode controls and strict measurement handling

# Tuesday October, 13

## 12:00am - 12:29am (0.48 Hours)
- Validated the correlated-noise implementation,
  - 263 automated tests passed
  - Verified mathematical relationships, deterministic behavior, and Authentication-v2 compatibility

## 12:15pm - 2:01pm (1.77 Hours)
- Continued development and validation of the integrated Majority-3 correlated-noise authentication experiment harness.
- Implemented experimental infrastructure for,
  - Matched single-read and Majority-3 policy comparisons
  - Five independent/common-mode/correlated-noise conditions
  - Reconstruction and session false-rejection measurements
  - Stage-level acquisition, reconstruction, and authentication timing
  - Statistical analysis and population-cluster bootstrapping
  - Deterministic trial planning and evidence generation
- Addressed the seven independent-audit findings (F1-F7),
  - Strengthened handshake/session/window evidence reconciliation
  - Distinguished authorization faults from legitimate credential rejection
  - Corrected measured-reading and validation-replay resource accounting
  - Strengthened output-directory and historical-evidence protection
  - Clarified disclosure of reproducible synthetic credentials
  - Suppressed misleading one-population confidence intervals
  - Improved paired-bootstrap and CLI validation tests

## 3:58pm - 5:10pm (1.20 Hours)
- In lab with Keegan
- Decided the direction of our presentation
- Planned out presentation content and delivery plan
- Updated slides with all relevant content from all weeks of work thus far

## 9:01pm - 10:04pm (1.05 Hours)
- Updated the experiment evidence format to revision 2.
- Completed corrective regression validation,
  - 449 scoped tests passed
  - Zero reported failures, errors, or skips
  - Six experiment schemas validated
- Finalized my portion of presentation
- Completed the October 13 corrective implementation report

# Wednesday October, 14

## 2:20pm - 6:15pm (3.92 Hours)
- Received and reviewed the independent re-audit of the corrected experiment harness,
  - All seven corrective findings verified
  - Independent review returned PASS
  - No remaining blockers identified for the nonformal smoke
- Completed the nonformal experiment preflight,
  - Verified source, configuration, and trial-plan hashes
  - Verified Python environment and dependency versions
  - Confirmed the expected 100-attempt experiment allocation
  - Confirmed historical evidence protection and fresh output directory
- Completed the first nonformal integrated Majority-3 authentication smoke,
  - 50 matched trials completed
  - 100 policy attempts completed
  - 200 measured PUF readings
  - Single-read: 47/50 correct reconstructions
  - Majority-3: 50/50 correct reconstructions
  - Three decoder failures, all under independent stress
  - 97 authenticated sessions established
  - 97 protected windows accepted
  - 97 authorized inference releases
  - Zero unauthorized inference releases

## 7:17pm - 8:20pm (1.05 Hours)
- Verified experimental evidence,
  - Two built-in reconciliation passes passed
  - 400 validation-replay readings
  - Three reference/setup readings
  - 603 total simulator measurement invocations
- Reviewed nonformal timing diagnostics,
  - Compared acquisition, reconstruction, establishment, and first-window timing
  - Identified first-use BCH/Numba compilation overhead
  - Documented limitations of the recording-consumer timing measurements
- Updated and reorganized all three Week 7 technical documents.
- Updated the Week 7 research log

## 10:35pm - 11:42pm (1.12 Hours)
- Practiced presentation with Keegan in-person

# Thursday October, 15

## 1:00pm - 2:40pm (1.67 Hours)
- Weekly meeting
- Presented with Keegan 
  - Listened to feedback from Dr. Garcia
  - I need to be more directive and planned out in what I am going to and not going to talk about
  - Struggled with "ums"
  - Need to check back in with Dr. Garcia in what information she thinks I should be explaining deeper and which is not as much important for presentation
- Listened to Zeeshawn's presentation
- Stayed after in the lab for roughly 30 mins debriefing with Keegan and planning our next steps
- Next presentation I need to make sure that my direction for each slide and topic is direct and chosen and to NOT deviate from it

# Friday October, 16

## 1:15pm - 1:50pm (0.58 Hours)
- Graduate capstone team consultation
- Presented our current up-to-date work
- Provided feedback and answered questions
- Established a plan for going forward and how we will help each other
  - Keegan and I agreed to lookover their initial plan for their expected project

# Sunday October, 18

## 8:12pm - 10:40pm (2.47 Hours)
- Reviewed the Week 7 correlated-noise authentication results and developed the next-stage three-arm scope
- Implemented the trusted stored-provisioned credential control so it could use the same credential-verification, admission, and session-authentication path as the two PUF policies, without runtime PUF acquisition or BCH decoding
- Worked through source matching and control-policy requirements for the new comparison, while keeping the full formal run disabled
- Reported 480 passing regression tests for the stored-credential integration checkpoint. This was an implementation/testing checkpoint, not a formal research execution

# Tuesday October, 20

## 11:01am - 1:30pm (2.48 Hours)
- Worked on the Week 8 three-arm experimental design and its scientific comparison objectives
- Refined the matched single-read, Majority-3, and stored-provisioned credential-source design, with the same downstream Authentication-v2 policy for all arms
- Reviewed the five modeled noise conditions, reconstruction outcomes, trial matching, timing exclusions, and the distinction between the 150-attempt nonformal pilot and the planned 90,000-attempt formal allocation

## 2:24pm - 3:36pm (1.20 Hours)
- Continued preparing the three-arm experiment for nonformal local validation, including planned source/configuration identities, study evidence, and test coverage
- Reviewed the test and preservation requirements for all three credential sources, including wrong-credential refusal before session authorization and protection against modification of old evidence bundles

## 7:34pm - 11:26pm (3.87 Hours)
- Reviewed the formal resource-feasibility risks of the larger three-arm study, including projected JSONL output, repeated source hashing, per-attempt validation, and memory retention
- Developed the bounded Windows resource-profiler controller/worker utility to observe a real 150-attempt workload without altering the scientific runner
- Implemented and corrected safety mechanisms including Windows Job Object containment, OS process/pipe identity checks, monitoring heartbeats, approved workload limits, and atomic accepted/pending profiler receipts
- Exercised profiler unit tests and reviewed native-Windows process-launch behavior; the later 55-test corrected checkpoint is included in the Week 8 technical summary, not presented as a formal experiment
- Completed local validation of the three-arm harness (35 dedicated tests plus the broader 203- and 237-test suites, 475 passing executions)
- Executed and audited the original 150-attempt nonformal three-arm pilot: 41/50 Single-Read sessions, 45/50 Majority-3 sessions, 50/50 stored sessions, 136 authorized releases, and zero unauthorized releases
- Addressed the independent pilot audit's validation-work accounting finding, introducing scoped two-pass receipts without changing the historical evidence; later recorded 483 passing test executions
- Prepared the formal three-arm methodology review. Final analysis choices, timing protocol, source freeze, and formal authority remained outstanding

# Wednesday October, 21

## 12:15am - 1:37am (1.37 Hours)
- Completed the initial accepted 150-attempt supervised baseline resource benchmark: 142.875 seconds and 459 schema self-checks
- Implemented the 16-entry content-keyed JSON Schema validator cache, preserved all instance validations, and reported 548 passing selected regression tests
- Preserved the historical evidence and source identities; no formal research run was performed

## 4:21pm - 5:19pm (0.97 Hours)
- Reviewed the independently audited schema-cache correction and verified the eight focused cache regression tests in the native project virtual environment
- Completed the preflight, reviewed-plan, dry-run, and resource checks for the new comparison session
- Executed the accepted optimized 150-attempt supervised benchmark, preserving two evidence-reconciliation passes and zero unauthorized releases
- Compared the optimized 48.734-second run with the 142.875-second baseline,
    - 65.9% observed runtime reduction 
    - 2.93x speedup
    - 459 to 5 schema-definition checks

## 6:45pm - 7:53pm (1.13 Hours)
- Polished and reviewed the primary Week 8 technical documents covering,
  - The three-arm methodology
  - Evidence validation 
  - Schema-cache optimization/benchmark
- Finalized Week 8 research-log and hours

# Thursday October, 22

## 1:00pm - 1:45pm (0.75 Hours)
- Weekly Meeting
- Listened to Zane's presentation
- Listened to Sadman's presentation

# Tuesday October, 27

## 11:09am - 1:31pm (2.37 Hours)
- Completed the Week 9 retrospective analysis of the October 20 three-arm authentication experiment
- Reconciled the preserved 150 experimental attempts across 50 matched trial-condition identities
- Analyzed the reliability differences between,
  - Single-Read
  - Majority-3 
  - Stored-Provisioned credential sources
- Reviewed,
  - Reconstruction failure classifications
  - Credential-verification outcomes
  - Authenticated-session success
  - Authorized inference-release behavior
- Evaluated the paired stress-condition results and stage-level software latency measurements
- Documented experimental findings, limitations, and interpretations

## 4:31pm - 6:01pm (1.50 Hours)
- Finalized the correlated-noise experimental methodology proposal
- Defined proposed operating-region selection criteria using,
  - Reconstruction FRR
  - Majority-3 reliability benefit
  - Device-level variation
  - Statistical precision
- Evaluated candidate noise magnitudes and the importance of maintaining fixed noise variance while varying correlation
- Reviewed whole-device versus population-cluster statistical resampling methods
- Prepared the methodology decision brief and outstanding research questions for Dr. Garcia

## 9:12pm - 10:40pm (1.47 Hours)
- Began evaluating evidence integrity, resource feasibility, and reproducibility of the existing authentication experiments
- Analyzed the October 21 resource-optimization results, including schema-validation overhead and evidence-finalization costs
- Reviewed the observed 65.9% workflow runtime reduction and identified which processing costs were actually improved
- Evaluated the proposed 90,000-attempt experiment's computational requirements, including PUF measurements, BCH decodes, and validation replay
- Identified memory-scaling risks involving retained experimental records and duplicated data during evidence finalization
- Distinguished measured resource consumption from projected full-scale requirements

## 11:06pm - 11:59pm (0.88 Hours)
- Completed the evidence-provenance and reproducibility review
- Verified the scope of preserved source/evidence manifests, numerical reconciliation, and historical validation receipts
- Examined unresolved source-fingerprint discrepancies and current experiment source-path requirements
Evaluated Keegan's preserved quality-validation results, regression-test evidence, and reproduction requirements
Reviewed the availability and integrity of the frozen synthetic dataset and saved model artifacts
Identified remaining requirements for independent reproduction in a compatible execution environment

# Wednesday October, 28

## 12:00am - 12:31am (0.52 Hours)
- Completed the cross-component PUF/SNN integration and timing evidence review
- Distinguished the three-arm authentication pilot from existing Single-Read authentication-through-trained-model experiments
- Evaluated Keegan's functional-equivalence findings and the measured processing-latency improvements from quality-arithmetic optimization
- Reviewed timing boundaries, accepted-path percentiles, and remaining limitations of the integrated software pipeline
- Organized the resource-feasibility, reproducibility, and integration findings for the consolidated Week 9 evidence report

## 5:12pm - 8:11pm (2.98 Hours)
- Reviewed Dr. Garcia's shared-noise feedback and refined the experimental methodology to measure how Majority-3 reconstruction reliability changes with correlated PUF measurement noise
- Developed a comprehensive shared-noise study specification, including,
  - Oscillator-noise equations
  - Correlation construction
  - Experimental conditions
  - Statistical analysis
  - Reproducibility requirements
- Established a four-candidate noise calibration sweep (σ = 0.10, 0.15, 0.20, 0.25) using 24 simulated devices and 3,840 planned authentication attempts
- Defined prespecified operating-point selection criteria using reconstruction failure rates, paired reliability improvements, statistical uncertainty, and device-level consistency
- Implemented a bounded Python calibration framework supporting deterministic experiment planning, supervised execution, evidence collection, and independent validation
- Integrated 10,000-draw paired device-level bootstrap analysis to account for repeated measurements and quantify uncertainty in Single-Read versus Majority-3 reconstruction performance
- Conducted an independent implementation audit, identifying and correcting two provenance issues involving reusable execution approvals and incomplete selection documentation
- Implemented single-use, run-bound authorization and separately recorded selection provenance to strengthen experimental reproducibility and prevent unauthorized reruns
- Completed 182 passing validation tests, including a successful 16-attempt supervised execution fixture and independent cross-sigma statistical verification
- Verified source integrity, experimental accounting, resource constraints, two-pass evidence reconciliation, and protections against incomplete or modified experimental results
- Prepared the calibration execution and analysis procedure,
  - Failure accounting
  - Timing interpretation
  - Resource profiling
  - Reproducibility

## 8:28pm - 10:59pm (2.52 Hours)
- Executed the initial shared-noise calibration,
  - Experiment interrupted after 543 of 3,840 attempts
  - Identified a Windows monitoring-file access failure
  - Preserved incomplete evidence and original authorization records
- Completed the calibration,
  - 24 simulated devices
  - 1,920 matched trials
  - 3,840 authentication attempts
  - 7,680 simulated PUF readings
  - Both evidence-reconciliation passes and standalone audit passed
- Analyzed reconstruction reliability across four noise magnitudes,
  - Selected sigma = 0.15 using the prespecified criteria
  - Single-Read FRR: 10.208%
  - Majority-3 FRR: 3.125%
  - Absolute reliability improvement: 7.083 percentage points
  - 95% paired bootstrap CI: [3.333, 11.250] percentage points
  - Reviewed device-level and population-group sensitivity results
- Evaluated authentication and resource outcomes,
  - 3,369 authenticated sessions and authorized releases
  - Four incorrect credentials independently rejected
  - Zero observed unauthorized releases
  - Approximately 405 seconds total experiment workflow
  - 1.568 GiB peak sampled private memory
  - No resource-limit violations
- Finalized the documentation and hours and updated slideshow

# Thursday October, 29

## 1:00pm - 2:56pm (1.93 Hours)
- Weekly meeting
- Listened to Yahia's presentation
- Stayed in lab after to work on Keegan's detector table reproduction
- Completed independent reproduction of Keegan's detector evaluation results.
- Executed the detector-metric reproduction using Python 3.12.4 on my local Windows desktop.
- Independently reproduced logistic regression and random forest results,
  - Logistic regression: 82.848% medium/high recall, 5.333% clean false-alert rate
  - Random forest: 87.953% medium/high recall, 2.944% clean false-alert rate
- Verified exact SHA-256 matches for both generated CSV tables.
- Preserved the terminal execution log, environment record, and reproduction receipt.
- Packaged the completed reproduction evidence into a ZIP for repository preservation.

## 5:54pm - 6:23pm (0.48 Hours)
- Finalized Keegan's reproduction
- Documented the detector table reproduction in the README in the week 9 results section including,
  - Reproduction methodlogy
  - Results
  - Limitations
- Added the work to my research log and updated my hours

# Wednesday November, 4

## 10:12pm - 11:59pm (1.78 Hours)
- Started shared noise calibration analysis
- More in depth analysis of the shared noise experiment
- Reviewed the calibration results comparing Single-Read and Majority-3 PUF acquisition policies.
- Investigated the measured 7.083-percentage-point improvement at the selected noise setting, σ = 0.15.
- Analyzed the whole-device bootstrap confidence interval and its interpretation.
- Reviewed the prespecified selection criteria to justify why σ = 0.15 was selected as the calibration operating point.
- Began organizing experimental evidence and numerical results into formal research documentation.

# Thursday November, 5

## 12:00am - 12:37am (0.62 Hours)
- Finalized the shared noise calibration analysis
- Verified that the operating-point justification included the statistical methodology, selected configuration, and numerical evidence.
- Documented the distinction between completed calibration results and the planned correlated-noise experiment.
- Reviewed the analysis for scientific accuracy and reproducibility limitations.

## 1:00pm - 2:40pm (1.67 Hours)
- Weekly meeting
- Listened to Warren's presentation
- Listened to Amruth's presentation
- Stayed in lab after to reconcile the calibration outcome
- Classifying the non-successful reconstruction outcomes into one of the four groups,
  - Correct Credential (Success)
  - BCH Decoder Failure
  - Invalid Format
  - Incorrect credential
- Investigated why unsuccessful reconstruction attempts occurred and how the authentication pipeline handled them.
- Began reconciling the 471 unsuccessful attempts with the 3,369 successfully authenticated and released sensor windows.

## 5:34pm - 8:02pm (2.47 Hours)
- Finished calibration polished documentation and classification
- Verified the classification totals: 3,369 correct credentials, 458 decoder failures, nine invalid-format outcomes, and four incorrect credentials.
- Traced the four incorrect credentials through independent verification and confirmed that each was rejected before session establishment.
- Examined downstream authentication behavior, including credential verification, session admission, HKDF invocation, and authorized sensor-window release.
- Confirmed that all 3,840 attempts were accounted for without double-counting unsuccessful outcomes.
- Completed and reviewed the formal Calibration Outcome Reconciliation and Authentication Security Analysis documentation
- Documented limitations involving historical source hashes, saved experimental evidence, and the distinction between authentication success and actual SNN inference.

# Friday November, 6

## 10:37am - 12:12pm (1.58 Hours)
- Started Virginia Tech CITI Human Subjects Research training.

## 1:34pm - 3:32pm (1.97 Hours)
- In lab work
- Reviewed and finalized documentation for the independent reproduction of Keegan's detector-performance tables.
- Completed the reviewer record documenting execution environment, verification commands, input integrity, and reproduced results.
- Documented matching SHA-256 values for the reproduced detector-family and per-fit CSV outputs.
- Clarified that the reproduction used preserved prediction scores and frozen thresholds rather than independently retraining the detector models.
- Completed Virginia Tech CITI Human Subjects Research training.

## 6:49pm - 7:57pm (1.13 Hours)
- Investigated historical calibration source-integrity discrepancies
- Reviewed the completed calibration's source manifests, historical validation receipts, and recorded source identities.
- Compared historical Git versions and preserved experiment snapshots against the original recorded SHA-256 digest.
- Searched available workstation directories, historical project locations, and backup locations for an untouched copy of the original source file.
- Inspected five archived ZIP packages containing 54 file members to identify any matching historical source evidence.
- Confirmed that the original exact-byte source identity could not be recovered from the accessible evidence.
- Confirmed that the numerical calibration results remain internally consistent despite the unresolved historical byte-provenance discrepancy.
- Verified that formal calibration acknowledgment remains blocked by the existing evidence-audit requirements.
- Established that Dr. Garcia must review the provenance exception before formal calibration closure and subsequent experimental authorization can proceed.
- Finalized week 10 work
- Updated research log and finalized week 10 hours

# Sunday November, 8

## 4:05pm - 5:43pm (1.63 Hours)
- Investigated the historical Week 9 PUF calibration methodology and selection criteria.
- Examined Git history and preserved evidence to verify that the seven qualification gates were established before calibration execution.
- Analyzed the selection of σ = 0.15 and identified why σ = 0.10 failed the qualification requirements.
- Reviewed calibration provenance, reproducibility requirements, and supporting experimental records.

## 9:01pm - 11:56pm (2.92 Hours)
- Verified reconstruction failure-rate definitions and calculations, including BCH decoder failures, invalid padding, and incorrect credential recovery.
- Examined Single-Read and Majority-3 acquisition pairing, including shared initial measurements and independent additional readings.
- Evaluated the 10,000-resample whole-device bootstrap methodology and reported confidence intervals.
- Investigated the historical pipeline_timing.py source-hash discrepancy and compared preserved source identities.
- Assessed the proposed correlated-noise experiment, including mathematical noise construction, experimental controls, statistical endpoints, and reproducibility requirements.
- Identified outstanding implementation, resource-qualification, and authorization requirements.

# Wednesday November, 11

## 9:01pm - 10:52pm (1.85 Hours)
- Developed the proposed final correlated-noise experimental specification.
- Defined six experimental conditions covering ρ = 0, 0.50, 0.90, and 1.00, alongside nominal-noise and common-mode controls.
- Established the proposed allocation of 120 simulated devices, 50 matched trials per condition, and three credential-source policies, totaling 108,000 planned attempts.
- Specified reconstruction FRR, Majority-3 reliability improvement, and the principal attenuation measure A(0.90).
- Documented device-level bootstrap uncertainty, group-sensitivity analysis, seed separation, and experimental stopping rules.
- Examined technical-review findings concerning provenance, statistical reporting, and reproducibility.

## 11:10pm - 11:59pm (0.82 Hours)
- Refined the proposed experimental specification to address five technical-review findings.
- Clarified conditional measurement-noise variance and covariance, BER definitions, and statistical reporting denominators.
- Documented unresolved calibration-provenance limitations and required faculty decisions.
- Distinguished proposed scientific methodology from incomplete implementation and execution requirements.
- Verified closure of the specification's documentation issues and prepared the proposal for faculty review.

# Thursday November, 12

## 12:00am - 12:30am (0.50 Hours)
- Finalized Week 11 work,
  - Documentation
  - Research Log
  - Hours

## 1:00pm - 2:09pm (1.15 Hours)
- Weekly meeting
- Listened to Sriram's presentation
- Listened to Devon's presentation
- Listened to Colin and Grace's presentation

# Wednesday November, 18

## 6:24pm - 7:57pm (1.55 Hours)
- Reviewed the proposed Week 11 final correlated-noise study specification and transitioned into implementation.
- Developed the deterministic experimental configuration and planning framework,
  - Six experimental conditions
  - 120 simulated PUF devices
  - 36,000 matched trial blocks
  - 108,000 planned authentication attempts
- Implemented configuration validation and versioned planning schemas.
- Preserved matched first-reading identities between Single-Read and Majority-3.
- Validated the common-mode control's shared noise identities.
- Completed focused planner testing with 14 passing tests.

## 10:09pm - 11:59pm (1.83 Hours)
- Continued implementation of the final correlated-noise experimental components.
- Developed the measurement adapter using the existing RO-PUF simulator.
- Validated,
  - rho = 1 identical-reading behavior
  - Common-mode frequency-offset cancellation
  - Floating-point numerical fault rejection
  - Single-Read and Majority-3 measurement counts
- Implemented paired reconstruction-reliability statistical analysis,
  - Reconstruction FRR and C/D/I/W outcomes
  - Delta(rho) reliability comparison
  - A(rho) attenuation calculation
  - Whole-device and whole-group bootstrap methods
- Reviewed deterministic tests and incomplete-experiment refusal requirements.

# Thursday November, 19

## 12:00am - 12:15am (0.25 Hours)
- Continued reviewing the statistical-analysis implementation.
- Checked the separation between reconstruction outcomes and downstream authentication behavior.
- Organized the remaining evidence-integrity and execution requirements.

## 1:00pm - 1:37pm (0.62 Hours)
- Weekly meeting
- Listened to Sadman's presentation

## 6:17pm - 10:05pm (3.80 Hours)
- Continued implementation of the final experimental evidence and execution infrastructure.
- Developed the trusted evidence-reconciliation layer,
  - Planned-attempt identity validation
  - BCH reconstruction replay
  - Missing and duplicated evidence detection
  - Reconstruction outcome classification
  - Two-pass consistency checks
- Implemented the fixture-only durable evidence journal,
  - Started, completed, and fault transitions
  - SHA-256 content and continuity hashes
  - Atomic no-overwrite publication
  - Interrupted-write and recovery diagnostics
- Added failure-injection tests covering filesystem errors, partial writes, and invalid state transitions.
- Defined the protected enrollment and source-custody interfaces.
- Developed the guarded fixture execution controller.
- Verified that no callback begins before successful start publication.
- Tested interruption handling, duplicate-execution rejection, and incomplete-run detection.
- Reviewed Windows filesystem durability limitations and remaining production requirements.

# Friday November, 20

## 1:28am - 2:46am (1.30 Hours)
- Continued nonfinal integration of the experimental components.
- Connected actual simulated PUF acquisition, BCH reconstruction, evidence recording, and deterministic replay.
- Reviewed the isolated six-condition, three-policy experiment,
  - One simulated device
  - 18 nonfinal attempts
  - Matched Single-Read and Majority-3 measurements
  - Stored-Provisioned credential retrieval
- Verified all 18 evidence records passed local reconstruction replay and reconciliation.
- Reviewed the reported 176-test validation checkpoint, including 174 passes and two platform-dependent skips.
- Identified the remaining requirements for full-scale resource qualification, protected custody, source freezing, and scientific execution authorization.

# Thursday December, 3

## 1:00pm - 1:47pm (0.78 Hours)
- Weekly meeting
- Listened to Devon's presentation
- Listened to Zane's presentation

## 5:52pm - 7:44pm (1.87 Hours)
- Profiled the computational requirements of the final correlated-noise experiment.
- Investigated repeated journal inspection and evidence-validation bottlenecks.
- Developed an incremental journal-validation strategy to improve execution scalability.
- Integrated the actual PUF acquisition, BCH reconstruction, credential verification, and Authentication-v2 pathways into the experimental execution framework.
- Reviewed nonfinal execution results and experimental operation counts.

## 11:26pm - 11:59pm (0.55 Hours)
- Continued development of persistent experimental evidence and protected credential custody.
- Implemented segmented experimental journals and authenticated checkpoint records.
- Reviewed source and runtime identity verification requirements.

# Friday December, 4

## 12:00am - 12:51am (0.85 Hours)
- Continued development and validation of persistent experimental execution.
- Implemented protected enrollment storage and independent evidence reconciliation.
- Reviewed interruption handling, incomplete-run refusal, and experimental acceptance requirements.
- Identified and documented unintended reserved scheduling metadata regeneration during inherited planner testing.
- Established guarded regression execution to prevent further reserved-stream access.

## 1:30pm - 2:12pm (0.70 Hours)
- Investigated desktop execution-environment requirements.
- Evaluated native Windows and NTFS evidence-publication capabilities.
- Established the proposed Windows-native execution and durability policy.
- Reviewed process supervision, resource monitoring, and administrative custody requirements.
- Prepared terminal execution procedures.

## 3:21pm - 4:25pm (1.07 Hours)
- Conducted initial Windows execution qualification and guarded regression testing.
- Investigated subprocess initialization and virtual-environment process-ownership failures.
- Corrected Windows supervisor and worker initialization behavior.
- Reviewed process-interruption handling and evidence-preservation mechanisms.
- Prepared the corrected implementation for integrated qualification.

## 7:29pm - 8:17pm (0.80 Hours)
- Reviewed successful 18-attempt and 180-attempt qualification results.
- Verified experimental operation counts and agreement between separate reconciliation processes.
- Evaluated measured execution time, memory consumption, and evidence-storage requirements.
- Identified repeated checkpoint-prefix inspection as a major remaining scalability bottleneck.
- Initiated the full-scale computational resource feasibility assessment.

# Saturday December, 5

## 12:56am - 4:07am (3.18 Hours)
- Reviewed the computational feasibility of the complete 108,000-attempt experiment.
- Implemented incremental checkpoint retention to reduce repeated historical evidence inspection.
- Reduced projected checkpoint coverage work by approximately 98.12%.
- Developed the final execution candidate, including,
  - Bounded resource supervision
  - Protected experimental preparation
  - Single-use execution authorization
  - Process-separated reconciliation
  - Complete-study acceptance and statistical analysis
- Reviewed full-scale artificial metadata and reconciliation receipt requirements.
- Conducted additional guarded regression testing and integrated qualification attempts.
- Investigated and corrected supervisor initialization and source-integrity validation issues.
- Preserved unsuccessful qualification evidence and identified the remaining execution blockers.

# Sunday December, 6

## 6:13pm - 6:45pm (0.53 Hours)
- Investigated the remaining 180-attempt qualification failure and system-memory pressure.
- Improved supervisor resource-failure diagnostics.
- Evaluated process-local numerical-library thread restrictions to reduce memory consumption.
- Reviewed successful corrected 18-attempt and 180-attempt development demonstrations.
- Initiated qualification-007 using the corrected implementation.

## 8:40pm - 10:01pm (1.35 Hours)
- Reviewed the completed qualification results,
  - 628 guarded regression tests
  - 626 passed, two expected skips, zero failures
  - Successful 18-attempt and 180-attempt demonstrations
  - Matching verified populations across execution implementations
- Completed updated full-scale resource projections,
  - 16.64-hour unpadded execution estimate
  - 33.27-hour doubled execution estimate
- Completed artificial characterization of full-scale experimental metadata and reconciliation receipts.
- Evaluated remaining host memory and execution-resource requirements.
- Consolidated historical engineering reports and cleaned up repository documentation.
- Completed the final experiment implementation and execution documentation.
- Reconciled the existing Week 11 documentation with the current implementation.
- Updated the research log and recorded remaining pre-freeze requirements.

## 10:19pm - 11:59pm (1.67 Hours)
- Finalized proposed frozen correlated-noise experiment
- Updated existing documentation to reflect finalized design

# Monday December, 7

## 12:00am - 12:16am (0.27 Hours)
- Requested feedback/approval from Dr. Garcia on proposed frozen experiment
- Updated research log and hours

## 5:10pm - 6:24pm (1.23 Hours)
- Completed Virginia State Employee Safety and Disaster Awareness Testing
- Completed Cybersecurity Essentials for Student Employees
- Completed READ: Respect in Employment and Anti-Discrimination Complicance Training

# Tuesday December, 8

## 1:22pm - 2:17pm (0.92 Hours)
- In lab time with Keegan
- Our IRB proposal was reviewed by Sadman and he gave us feedback before submission.
- Worked on slideshow and presentation content in preparation for Thursday.

## 4:22pm - 6:30pm (2.13 Hours)
- Began the final correlated-noise experiment preparation process.
- Reviewed and documented faculty approval of the experimental methodology.
- Reviewed the frozen experimental configuration, source-code identity, and technical qualification evidence.
- Completed researcher technical acceptance and preparation authorization.
- Addressed insufficient system memory headroom before experiment preparation.
- Successfully completed supervised experiment preparation
  - Generated the experimental schedule for 108,000 planned attempts.
  - Prepared 120 simulated device enrollments.
- Conducted prepared-artifact integrity and reproducibility reviews.
- Identified filesystem access-control issues that prevented immediate scientific execution

## 8:09pm - 11:52pm (3.72 Hours)
- Continued troubleshooting operational issues preventing final experiment execution.
- Identified and corrected filesystem access-control violations caused by VS Code remaining open with interfering extensions.
- Resolved PowerShell evidence-verification and access-verification issues.
- Finalized prepared-artifact review and execution authorization.
- Launched the first supervised final correlated-noise experiment at approximately 10:36pm.
- Experiment terminated at 10:42pm due to an integrity fault during the second scientific attempt.
- Preserved the incomplete experiment and verified the archival and restoration of 2,259 files across seven artifact trees.
- Conducted a root-cause investigation of the execution failure.
- Identified a probable cause involving hardcoded fixture identities within the production execution path.
- Identified gaps in production qualification coverage and runtime exception diagnostics.
- Developed a proposed corrective approach involving implementation corrections and targeted regression testing

# Wednesday December, 9

## 9:30pm - 11:03pm (1.55 Hours)
- Finalized slideshow and presentation approach
- Practiced presentation of my slides
  - Focused on clear explanations of experiments and results

# Thursday December, 10

## 11:32am - 12:36pm (1.07 Hours)
- Practiced presentation with Keegan
- In-person preparation of delivery
- Gave feedback of each other's section and presentation

## 1:00pm - 2:20pm (1.33 Hours)
- Weekly meeting
- Listened to Zeeshawn's presentation
- Listened to Warren's presentation
- Listened to Colin and Grace's presentation
- Listened to Yahia's presentation
- Presented with Keegan to the group
  - Overall, delivery was solid
  - Still need to work on my "umm" tendenacy
  - The audience appeared engaged during my slides