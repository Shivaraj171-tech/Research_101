# Ultrasound basics: how an image is made, and how to read grey

An ultrasound machine is a sonar: it sends short pulses of sound into the body and listens for echoes. Everything you see on the screen, including every artifact, follows from that.

**By the end you can**

- Explain how echo timing becomes depth
- Use the four echogenicity terms correctly
- Pick a probe using the frequency–depth trade-off
- Recognise shadowing, enhancement, mirror and reverberation artifacts

## Pulse and echo

A piezoelectric crystal in the probe converts an electrical pulse into a short burst of sound, then listens. Wherever the sound meets a boundary between tissues with different acoustic properties, part of it reflects. The machine assumes sound travels at **1540 m/s** in soft tissue, so the time an echo takes to return gives the depth of the boundary: **depth = speed × time ÷ 2** (the pulse goes there and back). Echo strength sets the brightness of the dot. Thousands of these lines, fired side by side, build a B-mode (brightness-mode) image.

*Figure: Speed of sound in soft tissue 1540 m/s (ACEP Sonoguide; StatPearls NBK570593). Even at 24 cm the round trip takes about a third of a millisecond, which is why images refresh in real time.*

## Reading grey: echogenicity

**Anechoic**No echoes: black. Simple fluid: blood, urine in the bladder, pericardial or pleural fluid.

**Hypoechoic**Darker than surroundings: muscle, some clotted blood, many lesions.

**Isoechoic**Same as neighbouring tissue: can make a structure "disappear".

**Hyperechoic**Bright: strong reflectors like bone surface, diaphragm, pleura, fat around the kidney.

Fresh blood is anechoic, which is why it shows as black on eFAST. As blood clots it can become more echogenic, one reason a clotted collection can be missed.

## Choosing a probe: frequency vs depth

Higher frequency gives finer detail but penetrates less; lower frequency reaches deeper but with coarser detail. Clinical ultrasound uses roughly 1–20 MHz.

**Curvilinear (curved)** 
Low frequency, wide deep view. The usual probe for the abdominal FAST windows.

**Phased array** 
Small footprint that fits between ribs: heart and lungs; used by some for the whole eFAST.

**Linear** 
High frequency (around 10–12 MHz), shallow, sharp rectangular image: the pleural line for pneumothorax.

**Orientation:** the probe has a marker. By convention it points to the patient's head in a sagittal view or the patient's right in a transverse view, and corresponds to the dot on the left of the screen (emergency medicine convention). Your robot's control and AI pipeline must preserve this mapping, or the left–right and head–foot meaning of images is lost.

## Artifacts: things on screen that aren't really there (or are missing)

**Acoustic shadow.** Bone or a stone reflects almost everything, leaving a black band behind it. Ribs cast shadows across RUQ and LUQ views.

**Posterior enhancement.** Sound passes easily through fluid, so tissue behind it looks brighter, as behind the bladder.

**Mirror image.** The diaphragm acts as a mirror: liver texture appears above it. Losing this mirror, and seeing the spine above the diaphragm, suggests hemothorax.

**Reverberation (A-lines).** Sound bounces between the probe and a strong reflector such as the pleura, making repeated parallel lines at equal spacing.

**Modes:** B-mode is the normal 2D picture. M-mode plots one line over time, used for lung sliding (seashore vs barcode, Lesson 6) and heart wall motion. Doppler shows flow and is not part of the standard eFAST.

**In the trauma bay**The scanning doctor adjusts depth and gain within seconds, rocks the probe between ribs to escape shadows, and asks for the patient's arm to be moved. These small manipulations are what make eFAST operator-dependent, and they are exactly the skills a robot has to learn or replace.

*Figure: Animated: how the image is made. A pulse travels down, echoes return from each boundary, the A-mode trace builds, and the B-mode image fills in line by line. Blood is black because it has no internal reflectors.*

## In depth: the physics and the controls

### How sound is made and received

The transducer (probe) contains many small piezoelectric crystals: materials that vibrate when a voltage is applied and generate a voltage when vibrated. The same crystals transmit and receive. A matching layer on the probe face and coupling gel on the skin remove air, because air reflects almost all ultrasound.

### What makes an echo

Each tissue has an acoustic impedance (density × speed of sound). Where impedance changes, part of the sound reflects. A large mismatch, such as soft tissue to bone or to air, reflects nearly everything, giving a bright line and a shadow behind it. Smooth flat surfaces (pleura, diaphragm) act as specular reflectors, like mirrors. Rough tissue produces scatter, small echoes that form the grainy texture called speckle. Attenuation is the gradual loss of energy with depth, mostly as heat; higher frequencies attenuate faster.

### Resolution

Axial resolution is the ability to separate two points along the beam; it improves with higher frequency (shorter wavelength). Lateral resolution separates points side by side and is best at the focal zone. Frame rate is how many images per second the machine produces; deeper imaging lowers it because echoes take longer to return.

### The controls a sonographer (or robot) adjusts

Depth sets how far down the image shows. Gain amplifies all returning echoes (too high and fluid looks grey, too low and organs look black). Time-gain compensation boosts deeper echoes to offset attenuation. Focus places the narrowest part of the beam. Presets (abdomen, cardiac, lung) set sensible defaults. For an automated system these settings are part of the control problem, not just the probe position.

### Planes and probe movements

Images are described by plane: sagittal (head-to-foot, side view), transverse (cross-section) and coronal (front-to-back slice, used in the flank views). Sonographers use five basic movements: slide (move across the skin), rock (tilt in the plane of the image), tilt or fan (tilt across the plane), rotate (turn about the probe's axis) and compress (press down). These map naturally onto robot degrees of freedom and are the vocabulary for describing a scan trajectory.

**Terms in this lesson:** Transducer · piezoelectric · gel · acoustic impedance · specular reflector · scatter · speckle · attenuation · axial and lateral resolution · focal zone · frame rate · depth · gain · TGC · presets · sagittal / transverse / coronal · slide, rock, fan, rotate, compress. Each is defined in the text above; key terms are also in the searchable glossary in Lesson 10.

**Key points**

- Depth = 1540 m/s × echo time ÷ 2; brightness = echo strength.
- Fluid, including fresh blood, is anechoic (black); bone, pleura and diaphragm are hyperechoic.
- Higher frequency means better resolution but less depth; curvilinear for abdomen, phased array between ribs, linear for pleura.
- Shadowing, enhancement, mirror and reverberation artifacts are physics, not anatomy, and several are used diagnostically.

## Check yourself

1. An echo returns after 130 µs. Roughly how deep is the reflector?
   - A. ~2 cm
   - B. ~10 cm
   - C. ~50 cm
   *Answer: B. 1540 m/s × 130 µs ÷ 2 ≈ 0.10 m = 10 cm.*

2. Fresh blood on ultrasound appears…
   - A. Anechoic (black)
   - B. Hyperechoic (bright)
   - C. Isoechoic
   *Answer: A. Fluid has few internal reflectors, so it is black.*

3. You need fine detail of the pleural line just under the skin. Which probe?
   - A. Low-frequency curvilinear
   - B. High-frequency linear
   - C. None
   *Answer: B. Higher frequency gives better resolution at shallow depth.*

4. What causes the black band behind a rib?
   - A. Posterior enhancement
   - B. Acoustic shadowing
   - C. Mirror artifact
   *Answer: B. Bone reflects or absorbs almost all the sound, so nothing returns from behind it.*

**Go deeper**

- [[ACEP Sonoguide: physics for the beginner](https://www.acep.org/sonoguide/basic/ultrasound-physics-and-technical-facts-for-the-beginner)](https://www.acep.org/sonoguide/basic/ultrasound-physics-and-technical-facts-for-the-beginner)
- [[StatPearls: ultrasound physics](https://www.ncbi.nlm.nih.gov/books/NBK570593/)](https://www.ncbi.nlm.nih.gov/books/NBK570593/)
- [[Ultrasound artifacts review](https://pmc.ncbi.nlm.nih.gov/articles/PMC3214508)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3214508)
