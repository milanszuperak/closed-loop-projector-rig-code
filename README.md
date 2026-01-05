# closed-loop-projector-rig-code
A closed-loop optogenetic activation system in which freely-moving larvae in individual arenas are behaviorally-monitored in real time, with a focused optogenetic light stimulus delivered to an animal when quiescence is detected.
Closed Loop Projector Rig Guide
Updated 1-5-2026
Contact: 	Patrick McClanahan pdmcclanahan@gmail.com
		Milan Szuperak	milan.szuperak@gmail.com

Overview
The projector rigs are loosely based on the DiBivort lab's MARGO system (Werkhoven et al. 2019, PLOS One) and consist of a projector and a camera pointed into an enclosed darkfield imaging setup that accommodates one LarvaLodge (Churgin et al. 2019, Nature Protocols). The enclosure is fan-ventilated, excludes all (rig 1) or most (rig 2) room light, and contains 830 nm IR LEDs plus an IR filter in front of the camera lens for darkfield illumination. The computer processes acquired images in real time and administers photostimuli by means of the projector based on activity / quiescence criteria chosen by the user (closed loop), allowing for bright light or optogenetic sleep deprivation as well as other experiments.
During an experiment, a Python program runs a continuous loop. During each cycle, one image is acquired and then subtracted from the previous cycle's image. Activity in each well is calculated based on the difference image, and stimuli are applied according to user settings during the Stimulation period of the experiment. Stimuli are not applied during the Pre-stimulation and Post-stimulation periods, allowing baseline and rebound behavior in the absence of photostimuli to be recorded.

Setting Up and Running an Experiment
1. Power on the hardware: computer, projector (indicator light should be blue), and gray power supply (powers IR lights and ventilation fans).
2. Place loaded LarvaLodge on the stage.
3. Open Spyder (Anaconda3), run camera_GUI.py. This will open a GUI for controlling the rig.
4. Click “SHOW LIVE” and adjust focus using the bottom ring on the camera lens, if necessary.
5. Click “RESET CAMERA ROIs” to align the camera ROIs with the LarvaLodge wells. A full sensor image from the camera will pop up. Click the middle of the top left well and then the middle of the bottom right well. A 4 x 6 grid of well centers will be generated and displayed.
6. Click “RESET PROJECTOR ROIs” to align the projector ROIs with the LarvaLodge wells. Look at the LarvaLodge and move the cursor off the right edge of the computer screen. It will appear in the area illuminated by the projector, which is treated as a second display. Click the middle of the top left and then bottom right wells. A 4 x 6 grid of well centers will be calculated and illuminated similar to step 5.
7. Close the rig door and click "SHOW LIVE" while adjusting imaging settings. Lens aperture is adjusted using the top ring on the lens. Exposure time is adjusted by typing an exposure time into the GUI box and clicking "SET EXPO. TIME (s)". Keep imaging settings, especially exposure time and median intensity, which is displayed on the GUI, consistent within a group of experiments.
8. Use “SET ACT. THRESH (0-255)” to set an activity threshold (see note on Activity Calculation) and “TEST ACT. THRESH” to display activity detected at that threshold. Active pixels are shown in green, and well ROIs are shown as faint white circles. When correctly set, larval movement and only larval movement should appear in green. Larvae occasionally cause reflections that may also be detected as activity. Keep the activity threshold consistent within a group of experiments.
9. To set stimulus criteria and record genotype / condition, click "SETUP WELLS". A window with a grid representing the LarvaLodge wells will pop up. The stimulus criteria for each well can be set by selecting a criterion from the choices along the bottom and clicking the wells you want to have that criterion. When setting wells as "Yoked" or "Special Yoked", first click the well you want to yoke (follower / control), then click the well you want to yoke to (leader / experiment), and repeat. (see note on Stimulus Criteria) 
You can type other information like genotype or treatment in the text boxes below each well. This information will be saved in the output but will not affect the stimuli received.
10. Setup the experiment. Click "SETUP EXPERIMENT" and change the entries in the new window to desired values. See experiment setup note.
11. Click "SET DATA DIR" to designate a directory for saving data.
12. Click "RUN EXPERIMENT". A dialogue box for setting the experiment name and the data directory will appear. All files associated with an experiment are saved in a directory beginning with a string representing the date and time and a user-specified name: YYYYMMDDHHMMSS_<name>. Clicking "RUN!" begins the experiment. Progress reports will be printed to the command line, check this to ensure that the experiment is running properly. Click "ABORT EXPERIMENT" to stop the experiment immediately. Data already generated will still be saved.
13. Click "EXIT" to close the GUI.

Data and Outputs
exp_pickle.pckl: a Python file containing variables from the experiment, including all user settings, ROIs, and well_info, which is the user input from "SETUP WELLS". Currently the only other place this information is guaranteed to appear is in the heatmap plots (see below) 
activity.csv: a .csv file where each column represents a well and each row represents a frame pair (starting with frames 1/2, 2/3, etc.). Well names are alphanumeric with the letter representing the row, and the number representing the column.
images: folder containing the original full resolution video images, each with a filename reflecting the time acquired.
act_images: folder containing video images where activity pixels are highlighted in green, ROIs are shown as faint light circles, and wells that were stimulated are designated with colored rings.
activity_by_well.png: heatmap of activity during the stimulus period, the actual average is shown as a number.
actogram.png: representation of the activity of each well (rows) over time (column), with warmer colors representing higher activity. actogram_with_stimuli.png: same as the actogram except that stimuli are shown as white chevrons.
avg_a_traces.png: the average activity over time of wells of each condition, smoothed with an averaging kernel of 1, 5, or 10 min duration for experiments of <30, 30 to 60, and >60 min duration, respectively. The shaded region represents the photostimulus period and color of the light.
avg_q_traces.png: equivalent to avg_a_traces, except fraction of time quiescent is plotted, with 1 being total quiescence within the duration of the averaging filter.
num_stimuli_delivered.png: depicts the number of stimuli delivered to each well as well as the average for each stimulus criterion. This is useful in special yoked control experiments to ensure that the controls are receiving a comparable number of stimuli.
quietogram_with_stimuli.png: equivalent to the actogram except fractional quiescence is shown, with dark purple being total quiescence.

stim_quiescence_by_well.png: heatmap of the fraction of frames quiescent for each well during the stimulus period, with the fraction shown as a number in the range 0 to 1.

Notes
Experiment Setup
The experiment consists of three distinct periods: Pre-stimulation, Stimulation, and Post-stimulation. During Pre- and Post-stimulation, one image is acquired and saved per frame interval, and activity is measured based on the two most recent frames, but there are no stimuli. During Stimulation, all of this happens AND stimuli are applied according to the stimulus criteria of each well. Therefore, the stimulus duration must be less than the frame interval by a wide enough margin to also imaging, activity calculation, and saving. In practice, a stimulus duration of 5 s and frame interval of 6 s works well and is often used because 6 s of continuous quiescence is thought to be indicative of sleep in fly larvae. For highly sensitive optogenetic reagents, a much shorter stimulus possibly at a lower power is likely to be more than adequate to generate a response. Note that the projector displays a combination of red, green, and blue light. "White" consists of an equal combination of red, green, and blue, etc. Experiment setup for special yoked (SY) and scheduled is somewhat more complicated and developed out of troubleshooting efforts during Fall 2019.

Other Buttons
"SNAPSHOT" and "SAVE SNAPSHOT" can be used to save an example image, if desired.
"DISCONNECT CAMERA" can be used to disconnect the camera so that it can be opened in Pylon, Basler's Camera application.
"RESET CAMERA" can be used to reconnect the camera, though "SHOW LIVE" and "SNAPSHOT"
should also do this.
"EXIT" is used to close the GUI.


Stimulus Criteria
Never: The well is never stimulated.
Always: The well is stimulated during every cycle in the stimulus period.
Active: The well is stimulated when activity is > 0.
Quiescent: The well is stimulated when activity = 0.
Yoked: The well is stimulated whenever the well it is yoked to is stimulated.
Special Yoked: The well is stimulated whenever the well it is yoked to is stimulated if certain other criteria are met (see note on Special Yoked Control) or a stimulus is added to its stimulus queue.
Scheduled: The well is stimulated at a regular interval during the stimulus period.
Skip: Excludes the well from stimuli and analysis.

Special Yoked Control
The special yoked control is an attempt to solve several issues that arose during yoked control test experiments using white light for deprivation. The overall problem was that the yoked control was sleep-deprived almost as much as the animal it was yoked to, which itself was stimulated when quiescent. To solve this problem, the special yoked control is stimulated only when active. If quiescent, a stimulus was added to that well's "queue" and applied when it became active. This simple solution did not entirely solve the problem. One issue is that (presumed to be) sleeping animals sometimes make slight, non-sustained movements such as tucking their heads in. To avoid stimulating yoked controls after such non-waking movements, the min cycles active parameter was added. A special yoked control must be active for at least min cycles active cycles to be stimulated. Another possible problem is that once many stimuli are queued, which may happen after the deprived animals habituate and stop responding, is that yoked controls are subject to a long train of consecutive stimuli, preventing them from falling asleep when they otherwise would. To avoid this problem, the max stimuli in period and period length parameters were added. Special yoked controls are not stimulated if the number of stimuli administered in the last period length cycles exceeds max cycles in period, resulting in a break in consecutive stimuli. Lastly, the total number of stimuli applied to the yoked control well under these constraints sometimes falls far behind the number applied to the deprived well. In the interest of controlling the total number of stimuli applied, which is the purpose of the yoked control, if the deficit exceeds the catchup trigger, the special yoked control is stimulated whenever activity is detected, just like a normal yoked control.

Activity Calculation
Consecutive frames are first smoothed by convolution with a 9 x 9 pixel Gaussian kernel, σ = 1 pixel, then the difference image is calculated. The absolute value of the difference image is thresholded by the activity threshold, a user-defined grayscale value ranging from 0 to 255. That is, any pixel whose value is greater than the activity threshold is set to 1, and the rest are set to zero. The activity in each well is the sum of the pixels within its circular ROI. If activity is zero, the well is considered quiescent, otherwise it is considered active.

Software
The Python code was written in Python 3.7.6 using the Spyder IDE. If using a new computer, several packages may need to be installed to run the GUI. To do this, run pip install <name of package> in the Python command window in Spyder. Additionally, Basler's Python support module, called PyPython, needs to be installed. The appropriate .whl file needs to be downloaded (the one in the drivers folder has been tested and works), and installed by running the following command: 
pip install
pypylon-1.4.0-cp37-cp37m-win_amd 64.whl 
If the Python code crashes completely, you can totally reset it by restarting the kernel. To do this, click the 'X' in the corner of the command window.

Projector Adjustment
The zoom and focus of the projectors can be adjusted manually, and the "trapezoid" shape factor that compensates for projector tilt can be adjusted using the buttons on the projectors. 
When changing these settings, place a larvaLodge - sized piece of paper on the stage. Then open RGB.odp in LibreOffice Impress (free PowerPoint alternative), go to Slide Show view, and go to the slide with a white grid on a black background. It is best to zoom all the way out (smallest possible image) to concentrate the light as much as possible, then focus so that the white lines are crisp. If the grid lines appear warped, adjust the "trapezoid" shape factor to fix them, then refocus.

Measuring Power
Open RGB.odp in LibreOffice Impress and present a slide with the color whose power you wish to measure. Familiarize yourself with the power meter you are using. Typically, a power meter must be adjusted for the wavelength of light being measured. During measurement, you must position the meter such that the sensor is coplanar the plane in which the larvae would crawl during an experiment. Divide the reading by the illuminated area of the sensor to calculate power / area, the relevant quantity for larval illumination. In my experience, power measurement is finicky and seemingly fickle. Take the average of multiple measurements, and be aware that illumination could be systematically stronger or weaker in some parts areas the larvaLodge area. For this reason, I also recommend interleaving stimulated and non-stimulated wells during experiments.
 

GUI Screenshots
1.	Main figure after pressing "TEST ACT. THR."
   <img width="975" height="1003" alt="image" src="https://github.com/user-attachments/assets/0509df47-172b-4644-a25e-de6c558871b3" />

 
3.	Full frame image after pressing "RESET CAMERA ROIs"
 <img width="975" height="773" alt="image" src="https://github.com/user-attachments/assets/463f11e1-4fbd-4ff0-a8d4-3cdd722d9813" />

 
3.	Dialogue box after pressing "SETUP WELLS"
 <img width="975" height="699" alt="image" src="https://github.com/user-attachments/assets/ed11d611-4ddf-4f53-821d-1a89d984ca47" />

 
4.	Dialogue box after pressing "SETUP EXPERIMENT"
 <img width="975" height="1046" alt="image" src="https://github.com/user-attachments/assets/462b0960-9cca-4527-8c18-d9d784234ff5" />

 
Known Issues
1. The "TEST ACT. THRESH" button uses two consecutive frames without any delay between them. It may be better to have a hard-coded interval (e.g. 1 s) or use the frame interval from the experiment settings. The latter could be very annoying if the interval is set too long.
2. The rings indicating stimuli in the live experiment output as well as saved activity images should match the color of the projector output, but might not in the saved version due to BGR / RGB issue with cv2.
3. Sundry errors are thrown during the plotting step at the end of an experiment.
