# -*- coding: utf-8 -*-
"""
Created on Wed Sep  4 10:31:03 2019

@author: PDMcClanahan

This script encodes a GUI that controls the Kayser Lab closed-loop sleep
deprivation projector rigs.

It requires the following custom python code:
    plotting_funcitons.py
    GUI_camera_operation.py
    
and the following sofware:
    Python 3.7, run in Spyder
    Pylon (camera software from Basler)
    pypylon (Basler Python module)

plus the modules imported below.

Please refer to the guide for more information.

PDM 9-4-2019

"""
#import pdb; pdb.set_trace() # debugger

#### Import modules
from tkinter import *
from tkinter import filedialog # needed for some reason
from PIL import Image, ImageTk, ImageDraw
from datetime import datetime
from functools import partial
from shutil import copyfile
import GUI_camera_operation as cam
import plotting_functions as plotf
import cv2
import time
import numpy as np
import os
import pickle


#### Camera control buttons / functions

def disconnect_button():
    print('disconnect camera pressed')
    cam.closeCamera()

    
def reset_button():
    print('camera parameter reset button pressed')
    cam.configCamera()
    cam.setROI(offsetX,offsetY,width,height)


def set_expo_time_button():
    print('set exposure time button pressed')
    global expo_time
    try:
        entered_expo_time = float(exposure_time_win.get()) # collect text from entry box
        if entered_expo_time > 0 and entered_expo_time < 30:
            expo_time = entered_expo_time
            cam.configCamera(gain,expo_time*1e05)
        else:
            print('Exposure time must be between 0 and 30 s.')
    except:
        print('Input not understood')
    
    exposure_time_win.delete(0,END)
    exposure_time_win.insert(0,str(expo_time))
    
    
def set_act_thresh_button():
    print('set activity threshold button pressed')
    global act_thresh
    try:
        entered_act_thresh = int(thresh_win.get()) # collects text from entry box
        if entered_act_thresh >= 0 and entered_act_thresh <= 255:
            act_thresh = entered_act_thresh
            print('Activity threshold set to ' +str(act_thresh),'.')
        else:
            print('Activity threshold must be between 0 and 255 grayscale values.')
    except:
        print('Input not understood')
    
    thresh_win.delete(0,END)
    thresh_win.insert(0,str(act_thresh))
    
    
def test_act_thresh_button():
    print('test activity pressed')
    global live, ph 
    if live:
        live = False
        restart_live = True
    else:
        restart_live = False
        
    # acquire images
    img_1 = cam.getSnapshot(show = False)
    img_2 = cam.getSnapshot(show = False)
    img_1_blurr = np.int16(cv2.GaussianBlur(img_1,(9,9),sigma))
    img_2_blurr = np.int16(cv2.GaussianBlur(img_2,(9,9),sigma))
    
    # find difference image
    diff = np.abs(img_2_blurr-img_1_blurr)
    ret,diff = cv2.threshold(diff,act_thresh,1,cv2.THRESH_BINARY)
    diff = np.uint8(diff)
    
    # display the difference image with activity pixels in green
    inds = np.nonzero(diff)
    img_R = np.ndarray(np.shape(diff),dtype='uint8'); img_R[:]=img_2; img_R[inds] = 0
    img_G = np.ndarray(np.shape(diff),dtype='uint8'); img_G[:]=img_2; img_G[inds] = 255
    img_B = np.ndarray(np.shape(diff),dtype='uint8'); img_B[:]=img_2; img_B[inds] = 0
    img_RGB = np.dstack((img_R,img_G,img_B))
            
    for ROI in range(len(cam_ROIs_x)):
        cv2.circle(img_RGB, (cam_ROIs_x[ROI],cam_ROIs_y[ROI]),CAM_circle_radius,
            (255,255,255), thickness=1,lineType=8, shift=0);
        im = Image.fromarray(img_RGB)
        im.thumbnail((600,600),resample = 2)
        ph = ImageTk.PhotoImage(im)
    
        imwin.configure(image = ph, bg = "black", width = 600)
    
    window.update()
    imtxt.config(text = 'Test activity image')
    
    
def snapshot_button():
    print('snapshot pressed')
    global ph, median, live, im_full # necessary or image disappears  
    live = False
    im_full = cam.getSnapshot(show = False);
    median = np.mean(im_full.flatten()) # (calculate before reformatting img)
    t0 = time.time()
    im = Image.fromarray(im_full)
    im.thumbnail((600,600),resample = 2)
    ph = ImageTk.PhotoImage(im)
    imwin.configure(image = ph, bg = "black", width = 600)
    
    # print median intensity
    imtxt.config(text = 'Snapshot, median intensity: '+'{:.1f}'.format(median))
    print('elapsed: '+str(time.time()-t0))


def save_snapshot_button():
    print('save snapshot pressed')
    try:
        ct = datetime.now()
        time_str = str(ct.year)+"{:02d}".format(ct.month)+ \
                    "{:02d}".format(ct.day)+"{:02d}".format(ct.hour)+ \
                    "{:02d}".format(ct.minute)+"{:02d}".format(ct.second)+ \
                    "{:03d}".format(round(ct.microsecond/1000))
        save_string_img = data_dir+"\\snapshot_"+time_str+".tif"
        cv2.imwrite(save_string_img,im_full)
        print('wrote: snapshot_'+time_str+".tif in "+data_dir+'.')
    except:
        print('Acquire an image first.')


def liveview_button():
    global live
    print('live view pressed')
    liveview
    if live:
        live = False
        imtxt.config(text = 'Live view off, median intensity: '+'{:.1f}'.format(median))
    else:
        live = True
        window.after(100, liveview)
        
    
def liveview():
    global ph, median # necessary or image disappears
    if live:  # see liveview_button
        im = cam.getSnapshot(show = False);
        median = np.mean(im.flatten()) # (calculate before reformatting img)
        im = Image.fromarray(im)
        im.thumbnail((600,600),resample = 2)
        ph = ImageTk.PhotoImage(im)
        imwin.configure(image = ph, bg = "black", width = 600)
        # show median intensity
        imtxt.config(text = 'Live view on, median intensity: '+'{:.1f}'.format(median)) 
        # After 1 second, call liveview again (create a recursive loop)
        window.after(50, liveview)


#### Experiment settings buttons / functions
                
def setup_exp_button():
    print('setup experiment pressed')
    global stim_BGR, stim_dur, frame_interval, pre_time, stim_time, post_time, min_cyc_active, max_cyc_stimulated, max_cyc_period, catchup, num_stim_scheduled
              
    def set_button():
        print('set button pressed')
        global stim_BGR, stim_dur, frame_interval, stim_time, pre_time, post_time, min_cyc_active, max_cyc_stimulated, max_cyc_period, catchup, num_stim_scheduled
        
        try:
            stim_BGR[0] = int(enter_blue_value_window.get())
            stim_BGR[1] = int(enter_green_value_window.get())
            stim_BGR[2] = int(enter_red_value_window.get())
            stim_dur = enter_stim_duration_window.get()
            stim_dur = [float(x) for x in stim_dur.split(',')]
            frame_interval = float(enter_frame_interval_window.get())
            pre_time = float(enter_pre_time_window.get())
            stim_time = float(enter_stim_time_window.get())
            post_time = float(enter_post_time_window.get())
            
            # parameters below added during testing)
            min_cyc_active = int(enter_min_cyc_active_window.get())
            max_cyc_stimulated = int(enter_max_cyc_stimulated_window.get())
            max_cyc_period = int(enter_max_cyc_period_window.get())
            catchup = int(enter_catchup_window.get())
            num_stim_scheduled = int(enter_num_stim_scheduled_window.get())

            print('Stimulus BGR set to '+str(stim_BGR)+'.')
            print('Stimulus duration set to '+str(stim_dur)+' s.')
            print('Frame interval set to '+str(frame_interval)+' s.')
            print('Pre stim. delay set to '+str(pre_time)+' min.')
            print('Stimulation time set to '+str(stim_time)+' min.')
            print('Post stim. time set to '+str(post_time)+' min.')
            
            print('Min cycles active set to '+str(min_cyc_active)+' cycles.')
            print('Max cycles stimulated set to '+str(max_cyc_stimulated)+' cycles.')
            print('Max cycle period '+str(max_cyc_period)+' cycles.')
            print('Catchup threshold set to '+str(catchup)+' stimuli in queue.')
            
            print('Number of stimuli scheduled set to '+str(num_stim_scheduled)+'.')
            stim_win.destroy()
            
        except:
            print('Input not understood')
        
    stim_win = Tk()
    stim_win.title('Setup experiment')
    stim_win.configure(background = "black")
    
    Label (stim_win,text="INPUT STIMULUS PARAMETERS:", bg = "black", fg = "white") .grid(row = 0, column = 0,columnspan = 2,padx=2, pady=2, sticky = W+E+N+S)
    
    Label (stim_win,text="Red value (0-255):", bg = "black", fg = "red") .grid(row = 1, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_red_value_window = Entry(stim_win, bg = "white")
    enter_red_value_window.grid(row = 1, column = 1,padx=2, pady=2, sticky = W+E)
    enter_red_value_window.insert(0,str(stim_BGR[2]))
    
    Label (stim_win,text="Green value (0-255):", bg = "black", fg = "#0f0") .grid(row = 2, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_green_value_window = Entry(stim_win, bg = "white")
    enter_green_value_window.grid(row = 2, column = 1,padx=2, pady=2, sticky = W+E)
    enter_green_value_window.insert(0,str(stim_BGR[1]))
    
    Label (stim_win,text="Blue value (0-255):", bg = "black", fg = "#00f") .grid(row = 3, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_blue_value_window = Entry(stim_win, bg = "white")
    enter_blue_value_window.grid(row = 3, column = 1,padx=2, pady=2, sticky = W+E)
    enter_blue_value_window.insert(0,str(stim_BGR[0]))
    
    Label (stim_win,text="Stimulus duration, #,#,#,etc (s):", bg = "black", fg = "#fff") .grid(row = 4, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_stim_duration_window = Entry(stim_win, bg = "white")
    enter_stim_duration_window.grid(row = 4, column = 1,padx=2, pady=2, sticky = W+E)
    enter_stim_duration_window.insert(0,str(stim_dur)[1:-1])
           
    Label (stim_win,text="Frame interval (s):", bg = "black", fg = "#fff") .grid(row = 5, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_frame_interval_window = Entry(stim_win, bg = "white")
    enter_frame_interval_window.grid(row = 5, column = 1,padx=2, pady=2, sticky = W+E)
    enter_frame_interval_window.insert(0,str(frame_interval))
    
    Label (stim_win,text="Pre-stimulation delay (min):", bg = "black", fg = "#fff") .grid(row = 6, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_pre_time_window = Entry(stim_win, bg = "white")
    enter_pre_time_window.grid(row = 6, column = 1,padx=2, pady=2, sticky = W+E)
    enter_pre_time_window.insert(0,str(pre_time))
    
    Label (stim_win,text="Stimulation duration (min):", bg = "black", fg = "#fff") .grid(row = 7, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_stim_time_window = Entry(stim_win, bg = "white")
    enter_stim_time_window.grid(row = 7, column = 1,padx=2, pady=2, sticky = W+E)
    enter_stim_time_window.insert(0,str(stim_time))
    
    Label (stim_win,text="Post-stimulation duration (min):", bg = "black", fg = "#fff") .grid(row = 8, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_post_time_window = Entry(stim_win, bg = "white")
    enter_post_time_window.grid(row = 8, column = 1,padx=2, pady=2, sticky = W+E)
    enter_post_time_window.insert(0,str(post_time))
    
    Label (stim_win,text="(SY, Sched only) Min cycles active:", bg = "black", fg = "#ff0") .grid(row = 9, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_min_cyc_active_window = Entry(stim_win, bg = "white")
    enter_min_cyc_active_window.grid(row = 9, column = 1,padx=2, pady=2, sticky = W+E)
    enter_min_cyc_active_window.insert(0,str(min_cyc_active))
    
    Label (stim_win,text="(SY, Sched only) Max stimuli in period:", bg = "black", fg = "#ff0") .grid(row = 10, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_max_cyc_stimulated_window = Entry(stim_win, bg = "white")
    enter_max_cyc_stimulated_window.grid(row = 10, column = 1,padx=2, pady=2, sticky = W+E)
    enter_max_cyc_stimulated_window.insert(0,str(max_cyc_stimulated))
    
    Label (stim_win,text="(SY, Sched only) Period length:", bg = "black", fg = "#ff0") .grid(row = 11, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_max_cyc_period_window = Entry(stim_win, bg = "white")
    enter_max_cyc_period_window.grid(row = 11, column = 1,padx=2, pady=2, sticky = W+E)
    enter_max_cyc_period_window.insert(0,str(max_cyc_period))
    
    Label (stim_win,text="(SY, Sched only) Catchup trigger:", bg = "black", fg = "#ff0") .grid(row = 12, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_catchup_window = Entry(stim_win, bg = "white")
    enter_catchup_window.grid(row = 12, column = 1,padx=2, pady=2, sticky = W+E)
    enter_catchup_window.insert(0,str(catchup))
    
    Label (stim_win,text="(Sched only) # of stimuli:", bg = "black", fg = "#f60") .grid(row = 13, column = 0,padx=2, pady=2, sticky = W+E+N+S)
    enter_num_stim_scheduled_window = Entry(stim_win, bg = "white")
    enter_num_stim_scheduled_window.grid(row = 13, column = 1,padx=2, pady=2, sticky = W+E)
    enter_num_stim_scheduled_window.insert(0,str(num_stim_scheduled))
    
    # set params / exit button
    Button(stim_win, text = "SET", command = set_button) .grid(row = 14, column = 0, columnspan = 2, padx=2, pady=2, sticky = W+E+N+S)

    # main loop (needs to run for window to appear)
    stim_win.mainloop()
    

def setup_wells_button():
    print('setup wells pressed')
    global stim_criteria, well_info, yoke_list, criterion, yoke_pressed, yoke_to
    
    criterion = 0
    yoke_pressed = 0
    yoke_to = -1
    
    # sets the stim criteria of a well when clicked on
    def stim_criteria_button_fun(w):
        global stim_criteria, yoke_pressed, yoke_to, yoke_list
        
        if criterion != 4 and criterion != 5:
            stim_criteria[w] = criterion
            stim_criteria_button_handles[w].configure(background = key_colors[stim_criteria[w]])
            stim_criteria_button_handles[w].configure(foreground = key_text_colors[stim_criteria[w]])
            stim_criteria_button_handles[w].configure(text = well_ids[w] + '\n' + key_text[stim_criteria[w]])
        
        elif criterion == 4 and yoke_pressed == 0:
            yoke_pressed = 1
            yoke_to = w
            print('Click the well you want to yoke to (self-yoking and yoke trains not supported)')
            stim_criteria[w] = criterion
            stim_criteria_button_handles[w].configure(background = key_colors[stim_criteria[w]])
            stim_criteria_button_handles[w].configure(foreground = key_text_colors[stim_criteria[w]])
            stim_criteria_button_handles[w].configure(text = well_ids[w] + '\n' + key_text[stim_criteria[w]])
        
        elif criterion == 4 and yoke_pressed == 1:
            yoke_list.update({well_ids[yoke_to]:well_ids[w]})
            print(yoke_list)
            stim_criteria_button_handles[yoke_to].configure(text = well_ids[yoke_to] + '\n' + key_text[stim_criteria[yoke_to]]+' to '+well_ids[w])
            yoke_pressed = 0
            
        elif criterion == 5 and yoke_pressed == 0:
            yoke_pressed = 1
            yoke_to = w
            print('Click the well you want to special yoke to (self-yoking and yoke trains not supported)')
            stim_criteria[w] = criterion
            stim_criteria_button_handles[w].configure(background = key_colors[stim_criteria[w]])
            stim_criteria_button_handles[w].configure(foreground = key_text_colors[stim_criteria[w]])
            stim_criteria_button_handles[w].configure(text = well_ids[w] + '\n' + key_text[stim_criteria[w]])
        
        elif criterion == 5 and yoke_pressed == 1:
            yoke_list.update({well_ids[yoke_to]:well_ids[w]})
            print(yoke_list)
            stim_criteria_button_handles[yoke_to].configure(text = well_ids[yoke_to] + '\n' + key_text[stim_criteria[yoke_to]]+' to '+well_ids[w])
            yoke_pressed = 0
        
    # user selects the stim criteria they want, then clicks on wells to apply it
    def key_button_fun(key):
        global criterion, yoke_pressed, yoke_to
        
        # change the value of criterion to match the button pressed
        criterion = key
        yoke_pressed = 0
        yoke_to = -1
        
    def done_button(): 
        
        # record user inputs for well info
        for w in range(len(well_info)):
            well_info[w] = well_info_entry_handles[w].get()
        
        # close window
        print(stim_criteria)
        grid_win.destroy()
    
    # create grid window
    grid_win = Tk()
    grid_win.title('Stimulate when...')
    grid_win.configure(background = "black")
     
    # key
    key_text = ['Never','Always','Active','Quiescent','Yoked','Special Yoked','Scheduled','Skip','Asleep']
    key_text_colors = ['#fff','#000','#000','#fff','#000','#fff','#000','#000','#fff'] # RGB vals 0-f
    key_colors = ['#000','#fff','#ff0','#00f','#0f0','#f00','#f60','#666','#818']
    key_button_handles = []
    
    # create a frame to hold the row of key buttons
    key_button_frame = Frame(grid_win,height = 2, width = 80, bg = '#000')
    key_button_frame.grid(row = 12, column = 0,columnspan = 6,padx=2, pady=2, sticky = W+E+N+S)
    
    for key in range(len(key_text)):
        key_button_handle =  Button(key_button_frame,height = 2,width = 10, text = key_text[key],bg=key_colors[key],fg=key_text_colors[key])
        key_button_handles.append(key_button_handle)
        key_button_handles[key].grid(row = 0, column = key,columnspan = 1,padx=2, pady=2, sticky = W+E+N+S)
        key_button_handles[key].configure(command = partial(key_button_fun,key))
        
    # populate grid window with labels and text entry boxes for each well
    well_info_entry_handles = []
    stim_criteria_button_handles = []
    w = 0
    
    well_grid_frame = Frame(grid_win)
    well_grid_frame.grid(row = 0, column = 0, rowspan = 1, columnspan =  7)
             
    for col in range(6): # row should go 0,1,2,3
        for row in range(0,8,2):
            #print('here!')
            stim_criteria_button = Button(well_grid_frame,height = 5, width = 10,text="Never", bg = "black", fg = "#fff")
            stim_criteria_button.grid(row = row, column = col,padx=2, pady=2, sticky = W+E+N+S)
            stim_criteria_button_handles.append(stim_criteria_button)
            stim_criteria_button_handles[w].configure(background = key_colors[stim_criteria[w]])
            stim_criteria_button_handles[w].configure(foreground = key_text_colors[stim_criteria[w]])
            stim_criteria_button_handles[w].configure(text = well_ids[w] + '\n' + key_text[stim_criteria[w]])
            #stim_criteria_button_handles[w].configure(command = lambda: stim_criteria_button_fun(numbers[w]))
            stim_criteria_button_handles[w].configure(command = partial(stim_criteria_button_fun,w))
            
            well_info_entry_window = Entry(well_grid_frame, bg = "white")
            well_info_entry_window.grid(row = row+1, column = col,padx=2, pady=2, sticky = W+E)
            well_info_entry_handles.append(well_info_entry_window)
            well_info_entry_handles[w].insert(0,well_info[w])
            
            w = w+1
            
    # set params / exit button
    Button(grid_win, text = "SET", command = done_button) .grid(row = 13, column = 0, columnspan = 7, padx=2, pady=2, sticky = W+E+N+S)
    grid_win.mainloop()


def set_data_dir_button():
    print('set data dir pressed')
    global data_dir
    
    data_dir_win = Tk()
    data_dir_win.withdraw
    data_dir = filedialog.askdirectory()
    
    print('Data directory changed to <'+data_dir+'>.')


def cam_ROIs_button():
    print('Set Camera ROIs pressed')
    print('Click the top left and bottom right wells of the Larva Lodge.')
    global cam_ROIs, cam_ROIs_x, cam_ROIs_y, CAM_circle_radius
    clicks_x, clicks_y = [],[]
    
    def drawCircle(event,x,y,flags,param):
        #global X,Y
        if event == cv2.EVENT_LBUTTONDOWN:
            cv2.circle(img,(x,y),30,(255,255,255),-1)
            clicks_x.append(x)
            clicks_y.append(y)
            
    cam.setROI() #resets to defaults
    img = cam.getSnapshot(show = False);
    cv2.namedWindow('Camera ROI image',cv2.WINDOW_NORMAL)
    cv2.imshow('Camera ROI image',img)
    cv2.resizeWindow('Camera ROI image', 804,608)
    cv2.moveWindow('Camera ROI image',50,50)
    cv2.setMouseCallback('Camera ROI image',drawCircle)
    
    while(1):
        cv2.imshow('Camera ROI image',img)
        k = cv2.waitKey(20) & 0xFF
        if len(clicks_x) ==  2:
            cv2.imshow('Camera ROI image',img) # repeating these lines ensure display of pt 2
            k = cv2.waitKey(20) & 0xFF
            print('Points chosen, calculating ROIs...')
            break
    
    # calculate ROI centers
    # lower and upper angles of the diagonal in the top left corner of the array
    theta = np.arctan(5.0/3.0)
    alpha = np.arctan(3.0/5.0)
    
    # length of the diagonal from top left to bottom right of the array
    diagonal = np.sqrt(np.square(clicks_x[0]-clicks_x[1])+np.square(clicks_y[0]-clicks_y[1]))
    
    # length of a vertical and horizontal step (these are equal in the Larva Lodge)
    vert = (diagonal*np.cos(theta))/3.0
    horiz = (diagonal*np.sin(theta))/5.0
    
    # angle of the diagonal and vertical and horizonal steps.
    # NB: y axis is displayed increasing in the down direction
    diagonal_angle = np.arctan((clicks_y[1]-clicks_y[0])/(clicks_x[1]-clicks_x[0]))
    vert_angle = diagonal_angle+theta
    horiz_angle = diagonal_angle-alpha
    
    # breakdown of the vertical and horizonal grid steps in x and y image coordinates
    vert_step_x = vert*np.cos(vert_angle)
    vert_step_y = vert*np.sin(vert_angle)
    horiz_step_x = horiz*np.cos(horiz_angle)
    horiz_step_y = horiz*np.sin(horiz_angle)
     
    # populate a grid of ROI coordinates
    cam_ROIs_x, cam_ROIs_y = np.empty([4,6]), np.empty([4,6])
    for row in range(4):
        for col in range(6):
            # calculate the ROI location
            cam_ROIs_x[row,col] = clicks_x[0] + (col*horiz_step_x) + (row*vert_step_x)
            cam_ROIs_y[row,col] = clicks_y[0] + (col*horiz_step_y) + (row*vert_step_y)
            # illuminate the ROI
            x = int(cam_ROIs_x[row,col])
            y = int(cam_ROIs_y[row,col])
            cv2.circle(img,(x,y),30,(255,255,255),-1)
            cv2.imshow('Camera ROI image',img) # repeating these lines ensure display of pt 2
            k = cv2.waitKey(100) & 0xFF
    
    time.sleep(2)
    
    file = open('C:\\Users\\Kayserlab\\Desktop\\projector_rig_code\\parameters\\camera_ROIs.pckl', 'wb')
    pickle.dump([cam_ROIs_x,cam_ROIs_y], file)
    file.close()    
    cv2.destroyAllWindows()
    print('Camera ROIs successfully saved!')
    
    # reset the camera sensor ROI
    cam_ROIs_x,cam_ROIs_y = np.uint16(cam_ROIs_x.flatten('F')),np.uint16(cam_ROIs_y.flatten('F'))# 'F' flattens them down columns and then accross rows (column major stype) 
    well_spacing_x = (cam_ROIs_x[20] - cam_ROIs_x[0]) / 5
    margin = np.round(0.75*well_spacing_x)
    offsetX = int(cam_ROIs_x[0]-margin)
    offsetY = int(cam_ROIs_y[0]-margin)
    width = int(2*margin + 5*np.round(well_spacing_x))
    height = int(2*margin + 3*np.round(well_spacing_x))
    CAM_circle_radius = int(0.9*(well_spacing_x/2))
    
    cam.setROI(offsetX,offsetY,width,height)
    cam_ROIs_x[:] = [a-offsetX for a in cam_ROIs_x]
    cam_ROIs_y[:] = [a-offsetY for a in cam_ROIs_y]
    
    # create a 3D array holding all the camera ROIs
    test_img = cam.getSnapshot(show = False)
    cam_ROIs = np.empty([test_img.shape[0],test_img.shape[1],len(cam_ROIs_x)])
    for ROI in range(len(cam_ROIs_x)):
        black_field = np.uint8(np.zeros(test_img.shape))
        new_ROI = black_field
        cv2.circle(new_ROI,(cam_ROIs_x[ROI],cam_ROIs_y[ROI]),CAM_circle_radius,(1),-1) # this draws on black field too!!!
        cam_ROIs[:,:,ROI] = new_ROI
    cam_ROIs = np.uint8(cam_ROIs)
    
def proj_ROIs_button():
    print('Set Projector ROIs pressed')
    print('Click the top left and bottom right wells of the Larva Lodge.')
    
    # would be nice to use live view for this function

    global proj_ROIs_x, proj_ROIs_y, PROJ_circle_radius
    clicks_x, clicks_y = [],[]
    
    def drawCircle(event,x,y,flags,param):
        #global X,Y
        if event == cv2.EVENT_LBUTTONDOWN:
            cv2.circle(img,(x,y),30,(0,255,0),-1) # 30 is ID of well, 45 prob good for stimulus
            clicks_x.append(x)
            clicks_y.append(y)
         
    img = np.zeros((800,1280,3), np.uint8)
    cv2.namedWindow('image')
    cv2.moveWindow('image',1920,-32)
    cv2.setMouseCallback('image',drawCircle)    
    
    while(1):
        cv2.imshow('image',img)
        k = cv2.waitKey(20) & 0xFF
        if len(clicks_x) ==  2:
            cv2.imshow('image',img) # repeating these lines ensure display of pt 2
            k = cv2.waitKey(20) & 0xFF
            print('Points chosen, calculating ROIs...')
            break

    # calculate ROI centers
    # lower and upper angles of the diagonal in the top left corner of the array
    theta = np.arctan(5.0/3.0)
    alpha = np.arctan(3.0/5.0)
    
    # length of the diagonal from top left to bottom right of the array
    diagonal = np.sqrt(np.square(clicks_x[0]-clicks_x[1])+np.square(clicks_y[0]-clicks_y[1]))
    
    # length of a vertical and horizontal step (these are equal in the Larva Lodge)
    vert = (diagonal*np.cos(theta))/3.0
    horiz = (diagonal*np.sin(theta))/5.0
    
    # angle of the diagonal and vertical and horizonal steps.
    # NB: y axis is displayed increasing in the down direction
    diagonal_angle = np.arctan((clicks_y[1]-clicks_y[0])/(clicks_x[1]-clicks_x[0]))
    vert_angle = diagonal_angle+theta
    horiz_angle = diagonal_angle-alpha
    
    # breakdown of the vertical and horizonal grid steps in x and y image coordinates
    vert_step_x = vert*np.cos(vert_angle)
    vert_step_y = vert*np.sin(vert_angle)
    horiz_step_x = horiz*np.cos(horiz_angle)
    horiz_step_y = horiz*np.sin(horiz_angle)
    
    # populate a grid of ROI coordinates
    proj_ROIs_x, proj_ROIs_y = np.empty([4,6]), np.empty([4,6])
    for row in range(4):
        for col in range(6):
            # calculate the ROI location
            proj_ROIs_x[row,col] = clicks_x[1] + (col*horiz_step_x) + (row*vert_step_x)
            proj_ROIs_y[row,col] = clicks_y[1] + (col*horiz_step_y) + (row*vert_step_y)
            # illuminate the ROI
            x = int(proj_ROIs_x[row,col])
            y = int(proj_ROIs_y[row,col])
            cv2.circle(img,(x,y),30,(255,255,255),-1)
            cv2.imshow('image',img) # repeating these lines ensure display of pt 2
            k = cv2.waitKey(100) & 0xFF
    time.sleep(2)
    
    # flip the ROIs for they correspond to the camera's perspective
    proj_ROIs_x,proj_ROIs_y = np.flip(proj_ROIs_x), np.flip(proj_ROIs_y)
        
    # save the ROIs for later    
    file = open('C:\\Users\\Kayserlab\\Desktop\\projector_rig_code\\parameters\\projector_ROIs.pckl', 'wb')
    pickle.dump([proj_ROIs_x,proj_ROIs_y], file)
    file.close()
    cv2.destroyAllWindows() # leaving the window open causes trouble when running a
    
    print('Projector ROIs successfully saved!')
    
    # reset the projector ROIs and circle radius currently in use
    file = open(r'C:\Users\Kayserlab\Desktop\projector_rig_code\parameters\projector_ROIs.pckl','rb')
    proj_ROIs_x,proj_ROIs_y = pickle.load(file)
    proj_ROIs_x,proj_ROIs_y = np.uint16(proj_ROIs_x.flatten('F')),np.uint16(proj_ROIs_y.flatten('F'))
    proj_well_spacing_x = abs((float(proj_ROIs_x[20]) - float(proj_ROIs_x[0])) / 5.0)
    PROJ_circle_radius = int(0.98*(proj_well_spacing_x/2))


#### Experiment function
def run_exp_button():
    # init_time is the time the experiment begins
    # t0 is the time at the beginning of each image-analyze-stimulate cycle
    print('run experiment pressed')
    global live,abort, stim_queue, exp_name, data_dir
    
    # convert current time to string for use in exp saving directory
    ct = datetime.now()
    exp_time_str = '\\'+str(ct.year)+"{:02d}".format(ct.month)+ \
                "{:02d}".format(ct.day)+"{:02d}".format(ct.hour)+ \
                "{:02d}".format(ct.minute)+"{:02d}".format(ct.second)
    
    # button press functions for inside exp info box
    
    #############
    
    # get user input for a descriptive directory name for the data
    def change_exp_name_button():
        global exp_name
        
        def set_button():
            global exp_name
            exp_name = exp_name_entry.get()
            exp_name_txt.configure(text='Exp. name: ' + exp_time_str + '_' + exp_name)
            exp_name_win.destroy()
            exp_name_win.quit()
            
        exp_name_win = Tk()
        exp_name_win.geometry('150x33+250+250') # WxH+xpos+ypos (from top left)
        exp_name_win.configure(background = "black")
        exp_name_entry = Entry(exp_name_win, bg = "black", fg = 'white')
        exp_name_entry.insert(0,exp_name)
        exp_name_entry.grid(row = 0,column =1,columnspan = 3, padx = 2, pady=2,sticky = W)
        Button(exp_name_win, text = "SET", command = set_button) .grid(row = 0, column = 0,columnspan = 1, padx=2, pady=2, sticky = W+E+N+S)
        exp_name_win.mainloop() # pop up exp name window
            
        
    def change_data_dir_button():        
        global data_dir
        data_dir_win = Tk()
        data_dir = filedialog.askdirectory()
        data_dir_txt.configure(text = 'Data dir: '+data_dir)
        #print(data_dir)
        data_dir_win.destroy()
        #data_dir_win.quit()
        
    
    def run_button():
        print('Experiment running!')
        exp_inf_win.destroy()
        exp_inf_win.quit()
    
    
    # exp info window - will pop up upon clicking "run exp"
    exp_inf_win = Tk()
    exp_inf_win.title('Input experiment name and data directory...')
    exp_inf_win.configure(background = "black")
    exp_inf_win.geometry('500x90+300+300') # WxH+xpos+ypos (from top left)
    
    exp_name_txt = Label(exp_inf_win, text='Exp. name: ' + exp_time_str + '_' + exp_name,bg = "black",fg="white", anchor = CENTER)
    exp_name_txt.grid(row = 0,column =1,columnspan = 6, padx = 2, pady=2,sticky = W)
    
    data_dir_txt = Label(exp_inf_win, text='Data dir.: ' + data_dir,bg = "black",fg="white", anchor = CENTER)
    data_dir_txt.grid(row = 1,column =1,columnspan = 6, padx = 2, pady=2,sticky = W)
    
    Button(exp_inf_win, text = "CHANGE", command = change_exp_name_button) .grid(row = 0, column = 0, padx=2, pady=2, sticky = W+E+N+S)
    Button(exp_inf_win, text = "CHANGE", command = change_data_dir_button) .grid(row = 1, column = 0, padx=2, pady=2, sticky = W+E+N+S)
    Button(exp_inf_win, text = "RUN!", command = run_button) .grid(row = 2, column = 0,columnspan = 7, padx=2, pady=2, sticky = W+E+N+S)
    
    print('1')
    
    exp_inf_win.mainloop() # pop up exp info window
    
    print('2')
    
    # end get user input for a descriptive directory name for the data
    
    ###########
    
    stim_per = False
    
    # forget any queued special yoked stimuli from before
    stim_queue = np.uint16(np.zeros(24))
    
    # set variables in minutes to seconds
    pre_time_s = pre_time*60
    stim_time_s = stim_time*60
    post_time_s = post_time*60
    
    # queue stimuli for the scheduled stimulus wells
    # (initializes with one extra stimulus exactly at the end of the stimulus
    # period and them pops that last one off leaving the proper number and a
    # one interval gap at the end)
    sched_times = np.linspace(pre_time_s,pre_time_s+stim_time_s,num = num_stim_scheduled+1)
    sched_times = sched_times[0:-1]
    sched_time_passed = False
    
    # turn off live view if necessary
    stim_BGR_t = tuple ([int(x) for x in stim_BGR]) #cv2.circle needs iterable color
    if live:
        live = False
        imtxt.config(text = 'Live view off, median intensity: '+'{:.1f}'.format(median))
    
    # make a copy of the experiment code in the experiment directory for reference
    exp_save_dir = data_dir+exp_time_str+'_'+exp_name+'\\'
    os.mkdir(exp_save_dir)
    os.mkdir(exp_save_dir+'code')
    copyfile(code_dir+'camera_GUI.py',exp_save_dir+'code\camera_GUI.py')
      
    # set up image saving
    if save_imgs:
        img_save_dir = exp_save_dir + '\\images\\'
        os.mkdir(img_save_dir)
        img_suffix = '.tif'
               
    # set up activity / time stamp saving
    if save_act:
        act_save_str = exp_save_dir + '\\exp_pickle.pckl'
        act_file = open(act_save_str, 'wb')
        act_all = np.array([])
        timestamps = []
        stim_frames = []
        for i in range(24): stim_frames.append([]);
        
    if save_show_act:
        show_act_img_save_dir = exp_save_dir + '\\activity_images\\'
        os.mkdir(show_act_img_save_dir)
        act_img_suffix = '_act.tif'
    
    # set up time
    init_time = time.time()
    cycle_count = 0
    light_inds = [] #np.zeros(len(well_activity))
    
    # turn on black background:
    proj_img_on = np.zeros((800,1280,3), np.uint8) # set to black, then populated with circles over ROIs each cycle
    proj_img_off = np.zeros((800,1280,3), np.uint8) # always black
    cv2.namedWindow('image')
    cv2.moveWindow('image',1920,-32)
    cv2.imshow('image',proj_img_off) # display black background
    k = cv2.waitKey(20) & 0xFF
    
    
    # SLEEP DEPRIVATION PRE LOOP
    
    # get initial image
    t0 = time.time()
    ct_1 = datetime.now()
    time_str = str(ct_1.year)+"{:02d}".format(ct_1.month)+ \
                "{:02d}".format(ct_1.day)+"{:02d}".format(ct_1.hour)+ \
                "{:02d}".format(ct_1.minute)+"{:02d}".format(ct_1.second)+ \
                "{:03d}".format(round(ct_1.microsecond/1000))
    img_1 = cam.getSnapshot(show = False)
    img_1_blurr = np.int16(cv2.GaussianBlur(img_1,(9,9),sigma))
    
    # save the first image
    if save_imgs:
        save_string_img = img_save_dir+time_str+img_suffix
        cv2.imwrite(save_string_img,img_1)
        print('wrote:'+time_str+img_suffix)
    print('Elapsed time:',round(time.time()-init_time),'seconds, cycles completed:',cycle_count)
    
    # wait before acquiring the second image and beginning sleep deprivation
    time_passed = time.time() - t0
    time_left = frame_interval - time_passed
    if time_left > 0:
        time.sleep(time_left)
    else:
        print('WARNING: Target time overshot by ',-time_left,'seconds!')
    
    
    # SLEEP DEPRIVATION LOOP
    
    while time.time()-init_time < (pre_time_s + stim_time_s + post_time_s) and abort == False:
        t0 = time.time()
        # acquire another image
        ct_2 = datetime.now()
        time_str = str(ct_2.year)+"{:02d}".format(ct_2.month)+ \
                "{:02d}".format(ct_2.day)+"{:02d}".format(ct_2.hour)+ \
                "{:02d}".format(ct_2.minute)+"{:02d}".format(ct_2.second)+ \
                "{:03d}".format(round(ct_2.microsecond/1000))
        img_2 = cam.getSnapshot(show = False)
        img_2_blurr = np.int16(cv2.GaussianBlur(img_2,(9,9),sigma))
        
        # find difference image
        diff = np.abs(img_2_blurr-img_1_blurr)
        ret,diff = cv2.threshold(diff,act_thresh,1,cv2.THRESH_BINARY) # src, threshold, 'high' value, method to use
        diff = np.uint8(diff)
    
        # calculate the activity in each well
        well_activity = np.zeros(cam_ROIs.shape[2]) # using zeros, not empty, because empty apparently means uninitialized, which is not empty
        for ROI in range(cam_ROIs.shape[2]): # changing ROIs from float to uint8 takes this from 3.7 to 0.7 secs
            well_activity[ROI] = np.sum(np.multiply(diff,cam_ROIs[:,:,ROI]))
            toc = time.time()
                       
        #well_activity[light_inds] = 0 # prevents double blinking during testing
        
        # run stimulus logic and update projector image if past start delay
        if time.time()-init_time > pre_time_s and time.time()-init_time < pre_time_s + stim_time_s:
            
            # determine if a scheduled stimulus time has passed
            if len(sched_times) > 0 and sched_times[0] < time.time()-init_time:
                sched_time_passed = True
                sched_times = sched_times[1:] # pop off latest scheduled time
            else:
                sched_time_passed = False
             
            stim_per = True
            # light up the active wells
            # 0 = never, 1 = always, 2 = when active, 3 = when quiescent, 4 = yoked, 5 = special yoked, 6 = skip, 7 = asleep
            light_inds = []
            for ROI in range(len(proj_ROIs_x)):
                # stimulate or not based on user criteria & activity, record stim frame
                if stim_criteria[ROI] == 1: # always stimulate      
                    cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                    light_inds.append(ROI)
                    stim_frames[ROI].append(cycle_count)
                elif stim_criteria[ROI] == 2: # stimulate when active
                    if well_activity[ROI] > 0:       
                        cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                        light_inds.append(ROI)
                        stim_frames[ROI].append(cycle_count)
                elif stim_criteria[ROI] == 3: # stimulate when quiescent
                    if well_activity[ROI] == 0:       
                        cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                        light_inds.append(ROI)
                        stim_frames[ROI].append(cycle_count)
                elif stim_criteria[ROI] == 4: # (simple) yoked control
                    ref = well_ids.index(yoke_list[well_ids[ROI]])
                    if stim_criteria[ref] == 1: # always
                        cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                        light_inds.append(ROI)
                        stim_frames[ROI].append(cycle_count)
                    elif stim_criteria[ref] == 2 and well_activity[ref] > 0: # active
                        cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                        light_inds.append(ROI)
                        stim_frames[ROI].append(cycle_count)
                    elif stim_criteria[ref] == 3 and well_activity[ref] == 0: # quiescent
                        cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                        light_inds.append(ROI)
                        stim_frames[ROI].append(cycle_count)
                    elif stim_criteria[ref] == 4 or stim_criteria[ref] == 5:
                        if ref == ROI:
                            print('WARNING: self-yoked wells are not stimulated')
                        else:
                            print('WARNING: Yoking to another yoked well not supported; yoke all controls to the exp well instead')
                        
                elif stim_criteria[ROI] == 5: # special yoked control
                    
                    if cycle_count > max_cyc_period:
                        
                        ref = well_ids.index(yoke_list[well_ids[ROI]])
                        
                        # case where well yoked to is always stimulated
                        if stim_criteria[ref] == 1: # always (no diff btwn yoked and special yoked here or with stim when quiescent)
                            cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                            light_inds.append(ROI)
                            stim_frames[ROI].append(cycle_count)
                        
                        # case where well yoked to is stimulated when active
                        elif stim_criteria[ref] == 2 and well_activity[ref] > 0: # active/active -> yoked control gets stimulated when it's quiescent
                            print("WARNING: Special yoking to 'stim when active' is not fully supported - max stim in a specified timeframe has not been implemented!!!")
                            if well_activity[ROI] == 0: # stimulate right away if quiescent
                                cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                                light_inds.append(ROI)
                                stim_frames[ROI].append(cycle_count)
                            elif well_activity[ROI] > 0: # add a stimulus to the queue if active
                                stim_queue[ROI] = stim_queue[ROI] + 1
                        
                        elif stim_criteria[ref] == 2 and well_activity[ref] == 0: # active/quiescent -> yoked control gets stimulated if it is quiescent and a stimulus is in the queue
                             if well_activity[ROI] == 0 and stim_queue[ROI] != 0: # stimulate if quiescent and a stimulus is queued
                                cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                                light_inds.append(ROI)
                                stim_frames[ROI].append(cycle_count)
                                stim_queue[ROI] = stim_queue[ROI] - 1
                        
                        # case where well special yoked to is stimulated when quiescent  
                        elif stim_criteria[ref] == 3 and well_activity[ref] == 0: # ref well is quiescent / stim when quiescent
                            #import pdb; pdb.set_trace() # debugger
                            # case 1: stimulute if active for min_cyc_active cycles AND there have not been too many recent stimuli
                            if well_activity[ROI] > 0 and np.sum(act_all[-(min_cyc_active-1):,ROI]==0) == 0 and len(list(set(stim_frames[ROI]).intersection(range(cycle_count-max_cyc_period,cycle_count))))<max_cyc_stimulated:
                                cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                                light_inds.append(ROI)
                                stim_frames[ROI].append(cycle_count)
                            # case 2: stimulate if active and "catchup" or more stimuli are queued 
                            elif well_activity[ROI] > 0 and stim_queue[ROI] > catchup:
                                cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                                light_inds.append(ROI)
                                stim_frames[ROI].append(cycle_count)
                            # case 3: add stimulus to queue 
                            else:
                                stim_queue[ROI] = stim_queue[ROI] + 1
                            
                        elif stim_criteria[ref] == 3 and well_activity[ref] > 0: # ref well is active / stim when quiescent -> stimulate if active for min_cyc_active and a stimulus is queued, otherwise do nothing
                            # case 1: stimulute if active for min_cyc_active cycles AND there have not been too many recent stimuli
                            if well_activity[ROI] > 0 and stim_queue[ROI] != 0 and np.sum(act_all[-(min_cyc_active-1):,ROI]==0) == 0 and len(list(set(stim_frames[ROI]).intersection(range(cycle_count-max_cyc_period,cycle_count))))<max_cyc_stimulated: # stimulate if quiescent and a stimulus is queued
                                cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                                light_inds.append(ROI)
                                stim_frames[ROI].append(cycle_count)
                                stim_queue[ROI] = stim_queue[ROI] - 1
                            #case 2: stimulate if active and "catchup" or more stimuli are queued 
                            elif well_activity[ROI] > 0 and stim_queue[ROI] > catchup:
                                cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                                light_inds.append(ROI)
                                stim_frames[ROI].append(cycle_count)
                                stim_queue[ROI] = stim_queue[ROI] - 1
                                
                        # unsupported cases (self-yoking and yoke chains)
                        elif stim_criteria[ref] == 4 or stim_criteria[ref] == 5:
                            if ref == ROI:
                                print('WARNING: self-yoked wells are not stimulated')
                            else:
                                print('WARNING: Yoking to another yoked well not supported; yoke all controls to the exp well instead')
                    else:
                        print('Skipping special yoked contols, not enough cycles have passed')
    
                elif stim_criteria[ROI] == 6: # scheduled stimuli
                    # add a stimulus to queue if scheduled time to queue a stimulus has passed
                    if sched_time_passed:
                        stim_queue[ROI] = stim_queue[ROI] + 1 
                    
                    # deliver a stimulus if the criteria are met
                    # (CURRENTLY THROWS ERROR IF NOT ENOUGH PRE TIME TO CHECK CRITERIA)
                    if well_activity[ROI] > 0 and stim_queue[ROI] != 0 and np.sum(act_all[-(min_cyc_active-1):,ROI]==0) == 0 and len(list(set(stim_frames[ROI]).intersection(range(cycle_count-max_cyc_period,cycle_count))))<max_cyc_stimulated: # stimulate if quiescent and a stimulus is queued
                        cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                        light_inds.append(ROI)
                        stim_frames[ROI].append(cycle_count)
                        stim_queue[ROI] = stim_queue[ROI] - 1
                    # deliver a stimulus if too many stimuli are queued and the relaxed "catchup" criteria are met
                    elif well_activity[ROI] > 0 and stim_queue[ROI] > catchup:
                        cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                        light_inds.append(ROI)
                        stim_frames[ROI].append(cycle_count)
                        stim_queue[ROI] = stim_queue[ROI] - 1
                
                elif stim_criteria[ROI] == 8: # stimulate when asleep
                    # check if enough frames have elapsed, and, if so, if there was no current or recent activity, stimulate if true
                    try:
                        if well_activity[ROI] == 0 and len(np.shape(act_all))>1 and len(act_all) > 3 and sum(act_all[:,ROI][-4:]) == 0:      
                            cv2.circle(proj_img_on,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),PROJ_circle_radius,stim_BGR_t,-1) #cv2.circle uses BGR, not RGB
                            light_inds.append(ROI)
                            stim_frames[ROI].append(cycle_count)               
                    except:
                        import pdb; pdb.set_trace()
            
        elif time.time()-init_time > pre_time_s + stim_time_s:
            print('no stimulus during the post-stimulus period')
            
        else:
            print('no stimulus during the pre-stimulus period')
        
        
        # display the most recent image to the GUI
        if show_act and cycle_count > 0:
            # activity pixels in green
            inds = np.nonzero(diff)
            img_R = np.ndarray(np.shape(diff),dtype='uint8'); img_R[:]=img_2; img_R[inds] = 0
            img_G = np.ndarray(np.shape(diff),dtype='uint8'); img_G[:]=img_2; img_G[inds] = 255
            img_B = np.ndarray(np.shape(diff),dtype='uint8'); img_B[:]=img_2; img_B[inds] = 0
            
            img_RGB = np.dstack((img_R,img_G,img_B))
            
            for ROI in range(len(cam_ROIs_x)):
                if cycle_count in stim_frames[ROI]:
                    cv2.circle(img_RGB, (cam_ROIs_x[ROI],cam_ROIs_y[ROI]),
                        CAM_circle_radius, (int(stim_BGR[2]), int(stim_BGR[1]),
                        int(stim_BGR[0])), thickness=5, lineType=8, shift=0);
                else:
                    cv2.circle(img_RGB, (cam_ROIs_x[ROI],cam_ROIs_y[ROI]),
                        CAM_circle_radius, (125,125,125), thickness=1,
                        lineType=8, shift=0);
            im = Image.fromarray(img_RGB)
            
        else:
            im = Image.fromarray(img_2)
        
        
        im.thumbnail((600,600),resample = 2)
        ph = ImageTk.PhotoImage(im)
        imwin.configure(image = ph, bg = "black", width = 600)
        #imwin.after(1, update_image)
        window.update()
        imtxt.config(text = 'Experiment image acquired at '+time_str)
        
        if stim_per:
            turn_on = True
            st_0 = time.time()
            for sd in stim_dur:
                if turn_on:
                    cv2.imshow('image',proj_img_on) # display stimulus image
                    k = cv2.waitKey(1) & 0xFF # 0 causes the program to get stuck here
                    time.sleep(sd) # blink on for the specified period
                    turn_on = False
                else:
                    cv2.imshow('image',proj_img_off) 
                    k = cv2.waitKey(1) & 0xFF
                    time.sleep(sd) # blink off for the specified period
                    turn_on = True
            
            cv2.imshow('image',proj_img_off) # display black background again, commenting this and next line causes a game of life scenario
            k = cv2.waitKey(1) & 0xFF
            
            st_f = time.time()
            print('Stimulus period took ',str(st_f-st_0),' s.')
            stim_per = False
            proj_img_on = np.zeros((800,1280,3), np.uint8) # reset the "on" image to all black
        
        # keep the activity measurement
        if save_act:
            #act_all.append(np.uint16(well_activity))
            if cycle_count == 0:
                act_all = well_activity    
            else:
                act_all = np.vstack((act_all,well_activity))
            timestamps.append(time.time())
        
        # save the image (optional)
        if save_imgs:
            #number = '{:05d}'.format(cycle_count+1)
            save_string_img = img_save_dir+time_str+img_suffix
            cv2.imwrite(save_string_img,img_2)
            print('wrote:'+time_str+img_suffix)
        
        # save the image with active pixels highlighted
        if save_show_act and cycle_count > 0:
            save_string_act_img = show_act_img_save_dir+time_str+act_img_suffix
            cv2.imwrite(save_string_act_img,img_RGB)
            print('wrote:'+time_str+act_img_suffix)
        
        # make the new image the old image and update the time acquired
        img_1_blurr = img_2_blurr
        ct_1 = ct_2
        
        # print progress
        cycle_count += 1
        print('Elapsed time:',round(time.time()-init_time),'seconds, cycles completed:',cycle_count)
        
        # run out the clock before starting next cycle
        time_passed = time.time() - t0
        time_left = frame_interval - time_passed
        if time_left > 0:
            time.sleep(time_left)
        else:
            print('WARNING: Target frame interval overshot by ',-time_left,'seconds!')
    
    # (END OF DEPRIVATION LOOP)
    
    # blink to signal end
    proj_img_1 = np.zeros((800,1280,3), np.uint8)
    for ROI in range(len(proj_ROIs_x)):
        cv2.circle(proj_img_1,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),55,(0,255,255),-1)
        cv2.circle(proj_img_1,(proj_ROIs_x[ROI],proj_ROIs_y[ROI]),50,(0,0,0),-1)
        light_inds.append(ROI)
    
    blink = 0
    while blink < 4:
        cv2.imshow('image',proj_img_1) # display black background
        k = cv2.waitKey(20) & 0xFF
        time.sleep(0.1) # stimulute for a second
        proj_img_2 = np.zeros((800,1280,3), np.uint8) # CHECK IF NEEDED (cv2.circle does weird things)
        cv2.imshow('image',proj_img_2) # display black background again, commenting this causes a wave artifact
        k = cv2.waitKey(20) & 0xFF
        time.sleep(0.1)
        blink = blink + 1

    # save record of activity and stimuli in a pickle
    if save_act:
        key = ['timestamps','act_all','stim_frames','stim_criteria','stim_BGR',
            'stim_dur','pre_time_s','stim_time_s','post_time_s','well_info',
            'well_ids','expo_time','gain','CAM_circle_radius','cam_ROIs_x',
            'cam_ROIs_y','PROJ_circle_radius','proj_ROIs_x','proj_ROIs_y',
            'act_thresh','sigma','yoke_list','min_cyc_active',
            'max_cyc_stimulated','max_cyc_period','catchup',
            'num_stim_scheduled','key']
        data = [timestamps,act_all,stim_frames,stim_criteria,stim_BGR,
                stim_dur,pre_time_s,stim_time_s,post_time_s,well_info,
                well_ids,expo_time,gain,CAM_circle_radius,cam_ROIs_x,
                cam_ROIs_y,PROJ_circle_radius,proj_ROIs_x,proj_ROIs_y,
                act_thresh,sigma,yoke_list,min_cyc_active,
                max_cyc_stimulated,max_cyc_period,catchup,num_stim_scheduled,
                key]
        pickle.dump(data, act_file)
        act_file.close()

    np.savetxt(exp_save_dir+'activity.csv',act_all,delimiter = ',',header = str(well_ids))    
    
    cam.closeCamera()
    imtxt.config(text = 'No image')
    if abort:
        print('Experiment aborted!')
        abort = False 
    else:
        print('Experiment over')
    
    # plotting
    plotf.agram_with_stim(exp_save_dir)
    plotf.agram(exp_save_dir)
    plotf.qgram_with_stim(exp_save_dir)
    plotf.q_a_heatmap(exp_save_dir)
    plotf.q_trace(exp_save_dir)
    plotf.a_trace(exp_save_dir)
    plotf.stim_totals(exp_save_dir)
    plotf.qboutnumdur_by_hour(exp_save_dir)
    print('Done plotting')

def abort_exp_button():
    global abort # considered local when assigned otherwise
    print('abort pressed')
    abort = True 
    window.update()

    
def exit_button():
    print('exit pressed')
    cam.closeCamera()
    window.destroy()
    window.quit()
    #exit() # throws an error, does not seem to be necessary
    
    
#### Do stuff before popping up the GUI

# variables in this section are accessible in the above functions

# code location (for making a copy of the code)
code_dir = "C:\\Users\\Kayserlab\\Desktop\\projector_rig_code\\"

# connect to the camera
cam.openCamera()
live = False

# DEFAULT VALUES (these will become user inputs)
act_thresh = 15 # 15 used for late sept / oct testing on larvae
act_thresh = 5 # used for testing on worms
min_cyc_active = 2 # cycles a special yoked control yoked to a stim when quiescent well must be active before it receives a stimulus
max_cyc_stimulated = 12 # cycles a special yoked control is allowed to be stimulated within the <max_cyc_period>
max_cyc_period = 13 # period in which a special yoked control is not allowed to have more than <max_cyc_stimulated> stimuli
num_stim_scheduled = 200 # number of stimuli planned for the scheduled stimuli
catchup = 5 # criteria for stimulation of yoked control get less stringent if stimuli in queue exceeds this number
sigma = 1 # for gaussian filtering the difference image
stim_dur = [.1] # time to leave lights on in seconds (list)
frame_interval = 1 # time from frame to frame in seconds
gain = 0 # camera gain
expo_time = 0.2 # camera exposure time
cam.configCamera(gain/10000,expo_time*1e05)
pre_time = 0 # time before stimuli start in min (except in exp function)
stim_time = .25 # time to run the stimulus regime in min (except in exp function)
post_time = 0 # time after stimulation to continue recording in min (except in exp function)
save_imgs,save_act = True,True
data_dir = r'C:\Users\Kayserlab\Desktop\data'
exp_name = 'noname'
abort = False
show_act, save_show_act = True, True # display active pixels on the GUI, save this
stim_when_active = False
stim_BGR = np.ndarray((3),dtype=np.uint8); stim_BGR[:] = [0,0,255]
well_info = []
stim_criteria = []
for i in range(24): well_info.append(''); stim_criteria.append(2);
alphabet = ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V','W','X','Y','Z']
numbers = ['1','2','3','4','5','6','7','8','9']
well_ids = []
for c in range(6): 
    for r in range(4): well_ids.append(alphabet[r]+numbers[c]) 
yoke_list = dict()
for w in range(24): yoke_list.update({well_ids[w]:well_ids[w]});
stim_queue = np.uint16(np.zeros(24))

# calculate camera ROIs (make file user-selectable later)
file = open(r'C:\Users\Kayserlab\Desktop\projector_rig_code\parameters\camera_ROIs.pckl','rb')
cam_ROIs_x,cam_ROIs_y = pickle.load(file)
cam_ROIs_x,cam_ROIs_y = np.uint16(cam_ROIs_x.flatten('F')),np.uint16(cam_ROIs_y.flatten('F'))# 'F' flattens them down columns and then accross rows (column major stype) 
well_spacing_x = (cam_ROIs_x[20] - cam_ROIs_x[0]) / 5
CAM_circle_radius = int(0.9*(well_spacing_x/2))
margin = np.round(0.75*well_spacing_x)
offsetX = int(cam_ROIs_x[0]-margin)
offsetY = int(cam_ROIs_y[0]-margin)
width = int(2*margin + 5*np.round(well_spacing_x))
height = int(2*margin + 3*np.round(well_spacing_x))

cam.setROI(offsetX,offsetY,width,height)
cam_ROIs_x[:] = [a-offsetX for a in cam_ROIs_x]
cam_ROIs_y[:] = [a-offsetY for a in cam_ROIs_y]

# create a 3D array holding all the camera ROIs
test_img = cam.getSnapshot(show = False)
cam_ROIs = np.empty([test_img.shape[0],test_img.shape[1],len(cam_ROIs_x)])
for ROI in range(len(cam_ROIs_x)):
    black_field = np.uint8(np.zeros(test_img.shape))
    new_ROI = black_field
    cv2.circle(new_ROI,(cam_ROIs_x[ROI],cam_ROIs_y[ROI]),CAM_circle_radius,(1),-1) # this draws on black field too!!!
    cam_ROIs[:,:,ROI] = new_ROI
cam_ROIs = np.uint8(cam_ROIs)

# calculate projector ROIs (make file user-selectable in the future)
file = open(r'C:\Users\Kayserlab\Desktop\projector_rig_code\parameters\projector_ROIs.pckl','rb')
proj_ROIs_x,proj_ROIs_y = pickle.load(file)
proj_ROIs_x,proj_ROIs_y = np.uint16(proj_ROIs_x.flatten('F')),np.uint16(proj_ROIs_y.flatten('F'))
proj_well_spacing_x = abs((float(proj_ROIs_x[20]) - float(proj_ROIs_x[0])) / 5.0)
PROJ_circle_radius = int(0.98*(proj_well_spacing_x/2))

# Pop up and populate the GUI
window = Tk()
window.title('Camera GUI')
window.configure(background = "black")

# create the label for displaying images
im = Image.open(r"C:\Users\Kayserlab\Desktop\projector_rig_code\20190827_IR_on_PRJ_off.bmp")
im.thumbnail((600,600),resample = 2)
ph = ImageTk.PhotoImage(im)
imwin = Label(window,image = ph, bg = "black", width = 600) 
imwin.grid(row = 0, column = 0, columnspan = 4, padx = 2, pady = 2)

# create the label for showing the median intensity and image time
imtxt = Label(window, text='(stock image)',bg = "black",fg="white", anchor = CENTER)
imtxt.grid(row = 1,column =0,columnspan = 3, padx = 2, pady=2,sticky = W)

# create labels dividing the controls into camera and experiment controls
Label(window, text='Camera Controls',bg = "black",fg="white", anchor = CENTER).grid(row = 2,column =0,columnspan = 2, padx = 2, pady=2,sticky = EW)
Label(window, text='Experiment Controls',bg = "black",fg="white", anchor = CENTER).grid(row = 2,column =2,columnspan = 2, padx = 2, pady=2,sticky = EW)

              
# CAMERA CONTROL BUTTONS

# connect button
Button(window, text = "DISCONNECT CAMERA", command = disconnect_button) .grid(row = 3, column = 1, padx=2, pady=2, sticky = W+E+N+S)

# liveview button
Button(window, text = "SHOW LIVE", command = liveview_button) .grid(row = 3, column = 0, padx=2, pady=2, sticky = W+E+N+S)

# snapshot button
Button(window, text = "SNAPSHOT", command = snapshot_button) .grid(row = 4, column = 0, padx=2, pady=2, sticky = W+E+N+S)

# save snapshot button
Button(window, text = "SAVE SNAPSHOT", command = save_snapshot_button) .grid(row = 4, column = 1, padx=2, pady=2, sticky = W+E+N+S)

# reset camera params button
Button(window, text = "RESET CAMERA", command = reset_button) .grid(row = 5, column = 1, padx=2, pady=2, sticky = W+E+N+S)

# set exposure time window
exposure_frame = Frame(window)
exposure_frame.grid(row = 5, column = 0, rowspan = 1, columnspan =  1, padx=2, pady=2, sticky = W+E+N+S)
Button(exposure_frame, text = "SET EXPO. TIME (s)",command = set_expo_time_button).grid(row = 0, column = 0, sticky = W+E+N+S)
exposure_time_win = Entry(exposure_frame, bg = "white",width = 5)
exposure_time_win.grid(row = 0, column = 1, sticky = W+E+N+S)
exposure_time_win.delete(0,END)
exposure_time_win.insert(0,str(expo_time))

# set threshold
thresh_frame = Frame(window)
thresh_frame.grid(row = 6, column = 0, rowspan = 1, columnspan =  1, padx=2, pady=2, sticky = W+E+N+S)
Button(thresh_frame, text = "SET ACT. THR. (0-255)",command = set_act_thresh_button).grid(row = 0, column = 0, sticky = W+E+N+S)
thresh_win = Entry(thresh_frame, bg = "white",width = 5)
thresh_win.grid(row = 0, column = 1, sticky = W+E+N+S)
thresh_win.delete(0,END)
thresh_win.insert(0,str(act_thresh))

# test activity threshold
Button(window, text = "TEST ACT. THR.",command = test_act_thresh_button).grid(row = 6, column = 1, sticky = W+E+N+S)


# EXPERIMENT CONTROL BUTTONS

# reset camera ROIs button
Button(window, text = "RESET CAMERA ROIs", command = cam_ROIs_button) .grid(row = 4, column = 2, padx=2, pady=2, sticky = W+E+N+S)

# reset projector ROIs button
Button(window, text = "RESET PROJECTOR ROIs", command = proj_ROIs_button) .grid(row = 4, column = 3, padx=2, pady=2, sticky = W+E+N+S)

# run experiment button
Button(window, text = "RUN EXPERIMENT", command = run_exp_button) .grid(row = 5, column = 2, padx=2, pady=2, sticky = W+E+N+S)

# abort experiment button
Button(window, text = "ABORT EXPERIMENT", command = abort_exp_button) .grid(row = 5, column = 3, padx=2, pady=2, sticky = W+E+N+S)

# setup experiment timing, stimulus color / duration, etc. button
Button(window, text = "SETUP EXPERIMENT", command = setup_exp_button) .grid(row = 3, column = 3, padx=2, pady=2, sticky = W+E+N+S)

# setup wells button
Button(window, text = "SETUP WELLS", command = setup_wells_button) .grid(row = 3, column = 2, padx=2, pady=2, sticky = W+E+N+S)

# set data saving directory button
Button(window, text = "SET DATA DIR", command = set_data_dir_button) .grid(row = 6, column = 2, padx=2, pady=2, sticky = W+E+N+S)

# exit button
Button(window, text = "EXIT", command = exit_button) .grid(row = 6, column = 3, padx=2, pady=2, sticky = W+E+N+S)

# main loop (needs to run for window to appear)
window.mainloop()


#### The end