# -*- coding: utf-8 -*-
"""
Created on Mon Sep 23 17:51:06 2019

@author: Kayserlab

This module contains plotting functions used by the projector rig camera_GUI
to create summary plots following an experiment.

PDM 9-25-2019

"""

# import pdb; pdb.set_trace() # debugger
import time
import pickle
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
import seaborn as sns

# data paths for testing
data_path = 'C:\\Users\\Kayserlab\\Desktop\\data\\20190926150531\\'
data_path = 'C:\\Users\\PDMcClanahan\\Dropbox\\Larva_Lodge_Projector\\exp_pickles\\1009_exp4_'
data_path = 'C:\\Users\\Kayserlab\\Desktop\\data\\20191024103829\\'
data_path = 'C:\\Users\\Kayserlab\\Desktop\\data\\20200217162402_test\\'

def q_trace(data_path):
    
    print('Creating plot of quiescence traces')
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    key = data[-1]
    timestamps = data[0]
    act_all = data[1]
    stim_criteria = data[3]
    stim_BGR = data[4]
    stim_dur = data[5]
    pre_time_s = data[6]
    stim_time_s = data[7]
    post_time_s = data[8]
    well_info = data[9]
    timestamps_0 = np.array([x - timestamps[0] for x in timestamps])
    
    # manually input well info (testing)
#    well_info = ['stim chrim','stim chrim','cntrl chrim','cntrl chrim',
#                 'stim chrim','stim chrim','cntrl chrim','cntrl chrim',
#                 'stim chrim','stim chrim','cntrl chrim','cntrl chrim',
#                 'stim -gal4','stim -gal4','cntrl -gal4','cntrl -gal4',
#                 'stim -gal4','stim -gal4','cntrl -gal4','cntrl -gal4',
#                 'stim -gal4','stim -gal4','cntrl -gal4','cntrl -gal4']
    
    # label traces by well_info if that was given, by stimulus criteria if not
    # find unique types of worms using a 'set', which only stores unique values once 
    well_types = np.array((list(set(well_info))))# can more easily manipulate numpy array
    

    
    if len(well_types) == 1 and well_types[0] == '': # no well info input
        for w in range(len(well_info)):
            if stim_criteria[w] == 0:
                well_info[w] = 'no stimulus'
            elif stim_criteria[w] == 1:
                well_info[w] = 'always stimulate'
            elif stim_criteria[w] == 2:
                well_info[w] = 'stim when active'
            elif stim_criteria[w] == 3:
                well_info[w] = 'stim when quiescent'
            elif stim_criteria[w] == 4:
                well_info[w] = 'yoked control'
            elif stim_criteria[w] == 5:
                well_info[w] = 'special yoked control'
            elif stim_criteria[w] == 6:
                well_info[w] = 'scheduled'
            elif stim_criteria[w] == 7:
                well_info[w] = 'skip'
#            elif stim_criteria[w] == 6:
#                well_info[w] = 'skipped'
        well_types = np.array((list(set(well_info))))    
    
    well_info = np.array(well_info)
    
    
    # arrange time periods to plot
    time_periods = [pre_time_s,stim_time_s,post_time_s]
        
    # get a human readable time
    title_time = time.asctime(time.localtime(timestamps[0]))
        
    # calculate quiescence from activity
    act_all = np.array(act_all)
    act_all = act_all.transpose()
    q_all = np.where(act_all>0.5, 0, 1)
    
    # smooth the quiescence, use larger kernels on longer datasets
    fps = len(timestamps_0)/timestamps_0[-1] # frames per second
    if timestamps_0[-1]<600: # no smoothing
        win_len = 1
        smooth_txt = ''
    elif timestamps_0[-1]<1801: # 1 min smoothing
        win_len = np.int(np.round(60*fps))
        smooth_txt = '1 min avg '
    elif timestamps_0[-1]<3601: # 5 min smoothing
        win_len = np.int(np.round(300*fps))
        smooth_txt = '5 min avg '
    else: # 10 min smoothing
        win_len = np.int(np.round(600*fps))
        smooth_txt = '10 min avg '
    
    window = np.ones([win_len])/win_len

    q_all_smooth = np.zeros(q_all.shape) # 
    for w in range(q_all.shape[0]):
        q_worm = q_all[w,:]
        q_worm_smooth = np.convolve(q_worm,window,mode = 'same')
        q_all_smooth[w,:] = q_worm_smooth
        #= np.concatenate(q_period_smooth,q_worm_smooth,axis = 1)
    
    mean_q_by_type = list()
    for wt in range(len(well_types)):
        mean_q_type = np.mean(q_all_smooth[well_info==well_types[wt],:],0)
        mean_q_by_type.append(mean_q_type)
    
    # plotting
    #%matplotlib qt # use to generate plot in new window
    
    # set up figure
    fig = plt.figure()
    ax = fig.add_subplot()
    ax.set_xlabel('time (s)')
    ax.set_ylabel(smooth_txt+'fraction quiescent')
    stim_RGB = tuple([stim_BGR[2],stim_BGR[1],stim_BGR[0]])
    ax.set_title('Quiescence by condition - '+ title_time + '\nStimuli: ' + str(stim_RGB) + ' for ' + str(stim_dur) + ' s')
    
    # plot traces
    smoothing_artifact = int(len(window)/2)+1
    for wt in range(len(mean_q_by_type)):
        mean_q_type = np.array(mean_q_by_type[wt])
        ax.plot(timestamps_0[smoothing_artifact:-smoothing_artifact],
                mean_q_type[smoothing_artifact:-smoothing_artifact])
                             
    RGB_shade = tuple([stim_BGR[2]/255,stim_BGR[1]/255,stim_BGR[0]/255])
    if sum(RGB_shade) > 2.5: RGB_shade = tuple([0,0,0])# make shading black if color was white or close to white
    ax.axvspan(time_periods[0],time_periods[0]+time_periods[1],
               facecolor=RGB_shade, alpha=0.1)
    ax.set_ylim(0,1)
    ax.legend(['stim chrim','stim -gal4','cntrl chrim','cntrl -gal4'],loc = 'upper right')
    ax.legend(well_types,loc = 'upper right')
    fig.savefig(data_path+'avg_q_traces.png',dpi=200,bbox_inches='tight')
    
    
def a_trace(data_path):
    
    print('Creating plot of activity traces')
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    key = data[-1]
    timestamps = data[0]
    act_all = data[1]
    stim_criteria = data[3]
    stim_BGR = data[4]
    stim_dur = data[5]
    pre_time_s = data[6]
    stim_time_s = data[7]
    post_time_s = data[8]
    well_info = data[9]
    timestamps_0 = np.array([x - timestamps[0] for x in timestamps])
    
    # manually input well info (testing)
#    well_info = ['stim chrim','stim chrim','cntrl chrim','cntrl chrim',
#                 'stim chrim','stim chrim','cntrl chrim','cntrl chrim',
#                 'stim chrim','stim chrim','cntrl chrim','cntrl chrim',
#                 'stim -gal4','stim -gal4','cntrl -gal4','cntrl -gal4',
#                 'stim -gal4','stim -gal4','cntrl -gal4','cntrl -gal4',
#                 'stim -gal4','stim -gal4','cntrl -gal4','cntrl -gal4']
    
    # label traces by well_info if that was given, by stimulus criteria if not
    # find unique types of worms using a 'set', which only stores unique values once 
    well_types = np.array((list(set(well_info))))# can more easily manipulate numpy array
    

    
    if len(well_types) == 1 and well_types[0] == '': # no well info input
        for w in range(len(well_info)):
            if stim_criteria[w] == 0:
                well_info[w] = 'no stimulus'
            elif stim_criteria[w] == 1:
                well_info[w] = 'always stimulate'
            elif stim_criteria[w] == 2:
                well_info[w] = 'stim when active'
            elif stim_criteria[w] == 3:
                well_info[w] = 'stim when quiescent'
            elif stim_criteria[w] == 4:
                well_info[w] = 'yoked control'
            elif stim_criteria[w] == 5:
                well_info[w] = 'special yoked control'
            elif stim_criteria[w] == 6:
                well_info[w] = 'scheduled'
            elif stim_criteria[w] == 7:
                well_info[w] = 'skip'
        well_types = np.array((list(set(well_info))))    
    
    well_info = np.array(well_info)
    
    # arrange time periods to plot
    time_periods = [pre_time_s,stim_time_s,post_time_s]
        
    # get a human readable time
    title_time = time.asctime(time.localtime(timestamps[0]))
        
    # rearrange activity
    act_all = np.array(act_all)
    act_all = act_all.transpose()
    a_all = act_all
    
    # smooth the activity using larger kernels on longer datasets
    fps = len(timestamps_0)/timestamps_0[-1] # frames per second
    if timestamps_0[-1]<600: # no smoothing
        win_len = 1
        smooth_txt = ''
    elif timestamps_0[-1]<1801: # 1 min smoothing
        win_len = np.int(np.round(60*fps))
        smooth_txt = '1 min avg '
    elif timestamps_0[-1]<3601: # 5 min smoothing
        win_len = np.int(np.round(300*fps))
        smooth_txt = '5 min avg '
    else: # 10 min smoothing
        win_len = np.int(np.round(600*fps))
        smooth_txt = '10 min avg '
    
    window = np.ones([win_len])/win_len

    a_all_smooth = np.zeros(a_all.shape) # 
    for w in range(a_all.shape[0]):
        a_worm = a_all[w,:]
        a_worm_smooth = np.convolve(a_worm,window,mode = 'same')
        a_all_smooth[w,:] = a_worm_smooth
    
    mean_a_by_type = list()
    for wt in range(len(well_types)):
        mean_a_type = np.mean(a_all_smooth[well_info==well_types[wt],:],0)
        mean_a_by_type.append(mean_a_type)
    

    # plotting
    #%matplotlib qt # use to generate plot in new window
    
    # set up figure
    fig = plt.figure()
    ax = fig.add_subplot()
    ax.set_xlabel('time (s)')
    ax.set_ylabel(smooth_txt+'average activity')
    stim_RGB = tuple([stim_BGR[2],stim_BGR[1],stim_BGR[0]])
    ax.set_title('Activity by condition - '+ title_time + '\nStimuli: ' + str(stim_RGB) + ' for ' + str(stim_dur) + ' s')
    #    ax.plot(timestamps_0[len(window)],mean_q_type,'b-',timestamps_0,mean_q_type_2,'k-')
    
    # plot traces
    smoothing_artifact = int(len(window)/2)+1
    for wt in range(len(mean_a_by_type)):
        mean_a_type = np.array(mean_a_by_type[wt])
        ax.plot(timestamps_0[smoothing_artifact:-smoothing_artifact],
                mean_a_type[smoothing_artifact:-smoothing_artifact])
                             
    RGB_shade = tuple([stim_BGR[2]/255,stim_BGR[1]/255,stim_BGR[0]/255])
    if sum(RGB_shade) > 2.5: RGB_shade = tuple([0,0,0])# make shading black if color was white or close to white
    ax.axvspan(time_periods[0],time_periods[0]+time_periods[1],
               facecolor=RGB_shade, alpha=0.1)
    #ax.set_ylim(0,1) # leave automatic
    ax.legend(well_types,loc = 'upper right')
    fig.savefig(data_path+'avg_a_traces.png',dpi=200,bbox_inches='tight')


# heatmap of activity (based on https://matplotlib.org/3.1.1/gallery/images_contours_and_fields/image_annotated_heatmap.html)
def agram_with_stim(data_path):
    print('Creating actogram with stimuli...')
    
    # load an experiment pickle, order is order saved in 
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    timestamps = data[0]
    act_all = data[1]
    stim_frames = data[2]
    stim_criteria = data[3]
    well_info = data[9]
    
    # get a human readable time
    title_time = time.asctime(time.localtime(timestamps[0]))
    
    # make timestamps count from zero
    timestamps[:] = [x  - timestamps[0] for x in timestamps]
    
    # set up well labels and arrange data
    well_types = np.array((list(set(well_info))))# can more easily manipulate numpy array
    if len(well_types) == 1 and well_types[0] == '': # no well info input
        for w in range(len(well_info)):
            if stim_criteria[w] == 0:
                well_info[w] = 'no stimulus'
            elif stim_criteria[w] == 1:
                well_info[w] = 'always stimulate'
            elif stim_criteria[w] == 2:
                well_info[w] = 'stim when active'
            elif stim_criteria[w] == 3:
                well_info[w] = 'stim when quiescent'
            elif stim_criteria[w] == 4:
                well_info[w] = 'yoked control'
            elif stim_criteria[w] == 5:
                well_info[w] = 'special yoked control'
            elif stim_criteria[w] == 6:
                well_info[w] = 'scheduled'
            elif stim_criteria[w] == 7:
                well_info[w] = 'skip'
                
        well_types = np.array((list(set(well_info))))    
    well_info = np.array(well_info)
    
    alphabet = ['A','B','C','D','E','F','G','H','I','J']
    wells = []
    for col in range(6):
        for row in range(4):    
            wells.append(alphabet[row]+str(col+1))
            
    for w in range(len(wells)):
        wells[w] = well_info[w]+' '+wells[w]
    
    timestamps[:] = [x  - timestamps[0] for x in timestamps]
    timestamps = np.array(timestamps)
    act_all = np.array(act_all)
    act_all = act_all.transpose()
    
    # set up figure
    fig, ax = plt.subplots()
    ax.set_title("Actogram with Stimuli, "+title_time)
    ax.set_xlabel("time (s)")
    fig.tight_layout()
    im = ax.imshow(act_all,aspect='auto')
    
    # set up axes
    try:
        x_tick_time_int = np.round(len(timestamps)/10) # want 10 xticks
        #import pdb; pdb.set_trace() # debugger
        x_tick_locs = np.arange(0,len(timestamps),x_tick_time_int)
        ax.set_xticks(x_tick_locs)
        ax.set_xticklabels(np.int16(timestamps[np.int16(x_tick_locs)]))
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right",
                 rotation_mode="anchor")   
    except:
        print('Exception occurred in actogram plotting')
    
    ax.set_yticks(np.arange(len(wells)))
    ax.set_yticklabels(wells)
    
    # add stimulus notations
    for w in range(len(wells)):
        for f in stim_frames[w]:
            text = ax.text(f, w, '^',
                           ha="center", va="center", color="w")
            
    # display and save
    plt.show()
    fig.savefig(data_path+'actogram_with_stimuli.png',dpi=200,bbox_inches='tight')
    
    
def agram(data_path):
    print('Creating actogram...')
    
    # load an experiment pickle, order is order saved in 
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    timestamps = data[0]
    act_all = data[1]
    stim_frames = data[2]
    stim_criteria = data[3]
    well_info = data[9]
    
    # get a human readable time
    title_time = time.asctime(time.localtime(timestamps[0]))
    
    # make timestamps count from zero
    timestamps[:] = [x  - timestamps[0] for x in timestamps]
    
    # set up well labels and arrange data
    well_types = np.array((list(set(well_info))))# can more easily manipulate numpy array
    if len(well_types) == 1 and well_types[0] == '': # no well info input
        for w in range(len(well_info)):
            if stim_criteria[w] == 0:
                well_info[w] = 'no stimulus'
            elif stim_criteria[w] == 1:
                well_info[w] = 'always stimulate'
            elif stim_criteria[w] == 2:
                well_info[w] = 'stim when active'
            elif stim_criteria[w] == 3:
                well_info[w] = 'stim when quiescent'
            elif stim_criteria[w] == 4:
                well_info[w] = 'yoked control'
            elif stim_criteria[w] == 5:
                well_info[w] = 'special yoked control'
            elif stim_criteria[w] == 6:
                well_info[w] = 'scheduled'
            elif stim_criteria[w] == 7:
                well_info[w] = 'skip'
                
        well_types = np.array((list(set(well_info))))    
    well_info = np.array(well_info)
    
    alphabet = ['A','B','C','D','E','F','G','H','I','J']
    wells = []
    for col in range(6):
        for row in range(4):    
            wells.append(alphabet[row]+str(col+1))
            
    for w in range(len(wells)):
        wells[w] = well_info[w]+' '+wells[w]
             
    timestamps[:] = [x  - timestamps[0] for x in timestamps]
    timestamps = np.array(timestamps)
    act_all = np.array(act_all)
    act_all = act_all.transpose()
    
    # set up figure
    fig, ax = plt.subplots()
    ax.set_title("Actogram, "+title_time)
    ax.set_xlabel("time (s)")
    fig.tight_layout()
    im = ax.imshow(act_all,aspect='auto')
    
    # set up axes
    try:
        x_tick_time_int = np.round(len(timestamps)/10) # want 10 xticks
        x_tick_locs = np.arange(0,len(timestamps),x_tick_time_int)
        ax.set_xticks(x_tick_locs)
        ax.set_xticklabels(np.int16(timestamps[np.int16(x_tick_locs)]))
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right",
                 rotation_mode="anchor")   
    except:
        print('An exception occurred/')
    ax.set_yticks(np.arange(len(wells)))
    ax.set_yticklabels(wells)
    
    # display and save
    plt.show()
    fig.savefig(data_path+'actogram.png',dpi=200,bbox_inches='tight')


def qgram_with_stim(data_path):
    print('Creating quietogram...')
    
    # load an experiment pickle, order is order saved in 
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    timestamps = data[0]
    act_all = data[1]
    stim_frames = data[2]
    stim_criteria = data[3]
    well_info = data[9]
    
    # get a human readable time
    title_time = time.asctime(time.localtime(timestamps[0]))
    
    # make timestamps count from zero
    timestamps[:] = [x  - timestamps[0] for x in timestamps]
    
    # set up well labels and arrange data
    well_types = np.array((list(set(well_info))))# can more easily manipulate numpy array
    if len(well_types) == 1 and well_types[0] == '': # no well info input
        for w in range(len(well_info)):
            if stim_criteria[w] == 0:
                well_info[w] = 'no stimulus'
            elif stim_criteria[w] == 1:
                well_info[w] = 'always stimulate'
            elif stim_criteria[w] == 2:
                well_info[w] = 'stim when active'
            elif stim_criteria[w] == 3:
                well_info[w] = 'stim when quiescent'
            elif stim_criteria[w] == 4:
                well_info[w] = 'yoked control'
            elif stim_criteria[w] == 5:
                well_info[w] = 'special yoked control'
            elif stim_criteria[w] == 6:
                well_info[w] = 'scheduled'
            elif stim_criteria[w] == 7:
                well_info[w] = 'skip'
                
        well_types = np.array((list(set(well_info))))    
    well_info = np.array(well_info)
    
    alphabet = ['A','B','C','D','E','F','G','H','I','J']
    wells = []
    for col in range(6):
        for row in range(4):    
            wells.append(alphabet[row]+str(col+1))
            
    for w in range(len(wells)):
        wells[w] = well_info[w]+' '+wells[w]
            
    timestamps[:] = [x  - timestamps[0] for x in timestamps]
    timestamps = np.array(timestamps)
    act_all = np.array(act_all)
    act_all = act_all.transpose()
    q_all = np.where(act_all>0.5, 0, 1)
    
    # set up figure
    fig, ax = plt.subplots()
    ax.set_title("Quietogram with Stimuli, "+title_time)
    ax.set_xlabel("time (s)")
    fig.tight_layout()
    im = ax.imshow(q_all,aspect='auto')
    
    # set up axes
    try:
        x_tick_time_int = np.round(len(timestamps)/10) # want 10 xticks
        x_tick_locs = np.arange(0,len(timestamps),x_tick_time_int)
        ax.set_xticks(x_tick_locs)
        ax.set_xticklabels(np.int16(timestamps[np.int16(x_tick_locs)]))
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right",
                 rotation_mode="anchor") 
    except:
        print('An exception occurred.')
    
    ax.set_yticks(np.arange(len(wells)))
    ax.set_yticklabels(wells)
    
    
    # add stimulus notations
    for w in range(len(wells)):
        for f in stim_frames[w]:
            text = ax.text(f, w, '^',
                           ha="center", va="center", color="k")
            
    # display and save
    plt.show()
    fig.savefig(data_path+'quietogram_with_stimuli.png',dpi=200,bbox_inches='tight')
    
    
def qgram(data_path):
    print('Creating quietogram with stimuli...')
    
    # load an experiment pickle, order is order saved in 
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    timestamps = data[0]
    act_all = data[1]
    stim_frames = data[2]
    stim_criteria = data[3]
    well_info = data[9]
    
    # get a human readable time
    title_time = time.asctime(time.localtime(timestamps[0]))
    
    # make timestamps count from zero
    timestamps[:] = [x  - timestamps[0] for x in timestamps]
    
    # set up well labels and arrange data
    well_types = np.array((list(set(well_info))))# can more easily manipulate numpy array
    if len(well_types) == 1 and well_types[0] == '': # no well info input
        for w in range(len(well_info)):
            if stim_criteria[w] == 0:
                well_info[w] = 'no stimulus'
            elif stim_criteria[w] == 1:
                well_info[w] = 'always stimulate'
            elif stim_criteria[w] == 2:
                well_info[w] = 'stim when active'
            elif stim_criteria[w] == 3:
                well_info[w] = 'stim when quiescent'
            elif stim_criteria[w] == 4:
                well_info[w] = 'yoked control'
            elif stim_criteria[w] == 5:
                well_info[w] = 'special yoked control'
            elif stim_criteria[w] == 6:
                well_info[w] = 'scheduled'
            elif stim_criteria[w] == 7:
                well_info[w] = 'skip'
        well_types = np.array((list(set(well_info))))    
    well_info = np.array(well_info)
    
    alphabet = ['A','B','C','D','E','F','G','H','I','J']
    wells = []
    for col in range(6):
        for row in range(4):    
            wells.append(alphabet[row]+str(col+1))
            
    for w in range(len(wells)):
        wells[w] = well_info[w]+' '+wells[w]
        
    timestamps[:] = [x  - timestamps[0] for x in timestamps]
    timestamps = np.array(timestamps)
    act_all = np.array(act_all)
    act_all = act_all.transpose()
    q_all = np.where(act_all>0.5, 0, 1)
    
    # set up figure
    fig, ax = plt.subplots()
    ax.set_title("Quietogram, "+title_time)
    ax.set_xlabel("time (s)")
    fig.tight_layout()
    im = ax.imshow(q_all,aspect='auto')
    
    # set up axes
    try:
        x_tick_time_int = np.round(len(timestamps)/10) # want 10 xticks
        x_tick_locs = np.arange(0,len(timestamps),x_tick_time_int)
        ax.set_xticks(x_tick_locs)
        ax.set_xticklabels(np.int16(timestamps[np.int16(x_tick_locs)]))
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right",
                 rotation_mode="anchor")
    except:
        print('An exception occurred')
    
    ax.set_yticks(np.arange(len(wells)))
    ax.set_yticklabels(wells)
    
    # display and save
    plt.show()
    fig.savefig(data_path+'quietogram.png',dpi=200,bbox_inches='tight')
    

def q_a_heatmap(data_path):
    print('Creating a plot of quiescence by well...')
    
    # dictionary for stimulus criteria
    stim_crit_lookup = {
            0:'(never)',
            1:'(always)',
            2:'(active)',
            3:'(quiescent)',
            4:'(yoked)',
            5:'(special yoked)',
            6:'(scheduled)',
            7:'(skip)'
            }
    
    # load an experiment pickle, order is order saved in 
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    key = data[-1]
    timestamps = data[0]
    act_all = data[1]
    stim_frames = data[2]
    stim_criteria = data[3]
    pre_time_s = data[6]
    stim_time_s = data[7]
    post_time_s = data[8]
    well_info = data[9]
    
    # get the frames in each time period
    timestamps  = np.array(timestamps)
    timestamps_0  = timestamps - timestamps[0]
    pre_inds = np.where(timestamps_0 < pre_time_s)
    stim_inds = np.where((timestamps_0 >= pre_time_s) & (timestamps_0 < (pre_time_s + stim_time_s)))
    post_inds = np.where(timestamps_0 >= (pre_time_s + stim_time_s))
    inds_list = list([pre_inds,stim_inds,post_inds])
    
    # get a human readable time
    title_time = time.asctime(time.localtime(timestamps[0]))
    
    # and arrange data
    act_all = np.array(act_all)
    act_all = act_all.transpose()
    
    # calculate average activity in each well in each time period
    act_rearranged = np.reshape(act_all,(4,6,act_all.shape[1]),order = 'F')
    act_mean_pre = np.mean(np.squeeze(act_rearranged[:,:,pre_inds]),axis=2)
    act_mean_stim = np.mean(np.squeeze(act_rearranged[:,:,stim_inds]),axis=2)
    act_mean_post = np.mean(np.squeeze(act_rearranged[:,:,post_inds]),axis=2)
    a_mean = list([act_mean_pre,act_mean_stim,act_mean_post])
    
    # calculate fraction of time quiescent in each well in each time period 
    q_all = np.where(act_all>0.5, 0, 1)
    q_rearranged = np.reshape(q_all,(4,6,q_all.shape[1]),order = 'F')
    q_sum_pre = np.sum(np.squeeze(q_rearranged[:,:,pre_inds]),axis=2)
    q_sum_stim = np.sum(np.squeeze(q_rearranged[:,:,stim_inds]),axis=2)
    q_sum_post = np.sum(np.squeeze(q_rearranged[:,:,post_inds]),axis=2)
    #q_sum = np.sum(q_rearranged,axis=2)
    q_fract_pre = np.uint8(q_sum_pre/np.size(pre_inds)*100)/100
    q_fract_stim = np.uint8(q_sum_stim/np.size(stim_inds)*100)/100
    q_fract_post = np.uint8(q_sum_post/np.size(post_inds)*100)/100
    
    q_fract = list([q_fract_pre,q_fract_stim,q_fract_post])
    title_period_txt = list(['Pre-Stimulus Period','Stimulus Period','Post-Stimulus Period'])
    save_period_txt = list(['pre_stim','stim','post_stim'])
    
    for p in range(3):
        if np.size(inds_list[p])>0:
            # quietogram
            q_fract_period = q_fract[p]
            fig, ax = plt.subplots()
            ax.set_title("Fraction of Time Quiescent, "+title_period_txt[p]+"\n"+title_time)
            fig.tight_layout()
            
            im = ax.imshow(q_fract_period,aspect='auto')
            
            # set up axes
            ax.set_xticks(np.arange(q_fract_period.shape[1]))
            ax.set_xticklabels(['1','2','3','4','5','6'])
            ax.set_yticks(np.arange(q_fract_period.shape[0]))
            ax.set_yticklabels(['A','B','C','D'])
              
            # show relative activities
            w = 0
            for c in range(6):
                for r in range(4):
                    if q_fract_period[r,c]<.65:
                        text = ax.text(c, r, str(q_fract_period[r,c])+'\n'+
                                       stim_crit_lookup[stim_criteria[w]]+'\n'+
                                       well_info[w],ha="center", va="center",
                                       color="w")
                    else:
                        text = ax.text(c, r, str(q_fract_period[r,c])+'\n'+
                                       stim_crit_lookup[stim_criteria[w]]+'\n'+
                                       well_info[w],ha="center", va="center",
                                       color="k")
                    w = w + 1
                    
            # display and save quiescence figure
            plt.show()
            fig.savefig(data_path+save_period_txt[p]+'_quiescence_by_well.png',dpi=200,bbox_inches='tight')
        
            # actogram
            fig, ax = plt.subplots()
            ax.set_title("Mean Activitiy, "+title_period_txt[p]+"\n"+title_time)
            fig.tight_layout()
            act_mean_period = a_mean[p]
            im = ax.imshow(act_mean_period,aspect='auto')
            
            # set up axes
            ax.set_xticks(np.arange(act_mean_period.shape[1]))
            ax.set_xticklabels(['1','2','3','4','5','6'])
            ax.set_yticks(np.arange(act_mean_period.shape[0]))
            ax.set_yticklabels(['A','B','C','D'])
              
            # show relative activities
            w = 0
            for c in range(6):
                for r in range(4): 
                    if act_mean_period[r,c]<.65:
                        text = ax.text(c, r, str(int(act_mean_period[r,c]))+'\n'+
                                       stim_crit_lookup[stim_criteria[w]]+'\n'+
                                       well_info[w],ha="center", va="center",
                                       color="w")
                    else:
                        text = ax.text(c, r, str(int(act_mean_period[r,c]))+'\n'+
                                       stim_crit_lookup[stim_criteria[w]]+'\n'+
                                       well_info[w],ha="center", va="center",
                                       color="k")
                    w = w + 1
            # display and save
            plt.show()
            fig.savefig(data_path+'activity_by_well.png',dpi=200,bbox_inches='tight')

           
def stim_totals(data_path):
    print('Creating boxplot of number of stimuli delivered to each larva')

    # load an experiment pickle, order is order saved in 
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    timestamps = data[0]
    act_all = data[1]
    stim_frames = data[2]
    stim_criteria = data[3]
    well_info = data[9]
    
    # find the number of stimuli experienced by each worm
    num_stim = [len(stim_frames[x]) for x in range(len(stim_frames))] 
      
    # stimulation categories / well types
    for w in range(len(well_info)):
        if stim_criteria[w] == 0:
            well_info[w] = 'no stimulus'
        elif stim_criteria[w] == 1:
            well_info[w] = 'always stimulate'
        elif stim_criteria[w] == 2:
            well_info[w] = 'stim when active'
        elif stim_criteria[w] == 3:
            well_info[w] = 'stim when quiescent'
        elif stim_criteria[w] == 4:
            well_info[w] = 'yoked control'
        elif stim_criteria[w] == 5:
            well_info[w] = 'special yoked control'
        elif stim_criteria[w] == 6:
            well_info[w] = 'scheduled'
        elif stim_criteria[w] == 7:
            well_info[w] = 'skip'
    well_types = np.array((list(set(well_info))))
    
    
    # organize stimulus totals by well type
    tot_num_stim = [[]]*len(well_types)
    for wt in range(len(well_types)):
        for w in range(len(well_info)):
            if well_info[w] == well_types[wt]:
                tot_num_stim[wt] = np.append(tot_num_stim[wt],num_stim[w])
    
    # plotting
    # set up figure
    ax = sns.swarmplot(data = tot_num_stim,zorder=0) # works
    sns.boxplot(data = tot_num_stim,showcaps = False,boxprops = {'facecolor':'None'},
                showfliers = False, width = 0.3)
    plt.xticks(range(len(well_types)),well_types)
    plt.ylabel('# stimuli')
    title_time = time.asctime(time.localtime(timestamps[0]))
    plt.title('# stimuli delivered on '+ title_time)
    plt.show()
    fig = ax.get_figure()
    fig.savefig(data_path+'num_stimuli_delivered.png',dpi=200,bbox_inches='tight')
    
    
def qboutnumdur_by_hour(data_path):
    
    # load data
    print('Creating table of bout number')
    file =open(data_path+'exp_pickle.pckl','rb')
    data = pickle.load(file)
    key = data[-1]
    timestamps = data[0]
    act_all = data[1]
    stim_criteria = data[3]
    stim_BGR = data[4]
    stim_dur = data[5]
    pre_time_s = data[6]
    stim_time_s = data[7]
    post_time_s = data[8]
    well_info = data[9]
    timestamps_0 = np.array([x - timestamps[0] for x in timestamps])

    # for each worm record the duration and number of each q bouts starting in each hour
    time_bins = np.arange(0,timestamps_0[-1],60*60)
    if time_bins[-1] != timestamps[-1]:
        time_bins = np.append(time_bins,timestamps_0[-1])
    
    bout_number_table = [[]]*len(act_all[0])
    bout_duration_table = [[]]*len(act_all[0])
    
    for w in range(len(act_all[0])):

        # find q bout start times and durations
        start_times = np.array([])
        durations = np.array([])
        search = True
        for f in range(len(act_all)):
            if act_all[f][w] == 0 and search == True:
                f_start = f
                search = False
            #elif act_all[f][w] == 0 and search == False:
                # do nothing
            #elif act_all[f][w] != 0 and search == True:
                # do nothing
            elif act_all[f][w] != 0 and search == False:
                durations = np.append(durations,timestamps_0[f] - timestamps_0[f_start])
                start_times = np.append(start_times,timestamps_0[f_start])
                search = True
        del f
        
        # group durations by hour
        #bout_dur_by_bin = list([len(time_bins)-1,0])
        bout_dur_by_bin = [[]]*(len(time_bins)-1)
        for binn in range(len(time_bins)-1):
            bin_bout_durs = [];
            for bout in range(len(durations)):
                if start_times[bout] >= time_bins[binn] and start_times[bout] < time_bins[binn+1]:
                    
                    #bout_dur_by_bin[binn] = concatenate(bout_dur_by_bin[binn],durations[bout])
                    #bout_dur_by_bin[binn].append(durations[bout])
                    bin_bout_durs.append(durations[bout])
            bout_dur_by_bin[binn] = bin_bout_durs
        del binn, bin_bout_durs
        
        avg_bout_durs = []
        bout_numbers = []
        for binn in range(len(time_bins)-1):
            bout_numbers.append(len(bout_dur_by_bin[binn]))
            if len(bout_dur_by_bin[binn]) > 0:
                avg_bout_durs.append(sum(bout_dur_by_bin[binn])/len(bout_dur_by_bin[binn]))
            else:
                avg_bout_durs.append(float("NaN"))
        
        bout_number_table[w] = bout_numbers
        bout_duration_table[w] = avg_bout_durs
        
    # create and save tables
    alphabet = ['A','B','C','D','E','F','G','H','I','J']
    header_strings = []
    w = 0
    for col in range(6):
        for row in range(4):    
            header_strings.append(alphabet[row]+str(col+1)+' '+well_info[w])
            w = w+1
        
        # save the tables
        np.savetxt(data_path+'bout_dur_by_hour.csv',np.transpose(bout_duration_table),delimiter = ',',header = str(header_strings))
        np.savetxt(data_path+'bout_num_by_hour.csv',np.transpose(bout_number_table),delimiter = ',',header = str(header_strings))

    

