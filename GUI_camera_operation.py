# -*- coding: utf-8 -*-
"""
Created on Wed Aug 28 08:49:17 2019

@author: Kayserlab

This module contains basic functions for controlling a Basler camera in Python.

PDM 8-8-2019

"""

from pypylon import pylon # need to install (see below)
from pypylon import genicam 
import matplotlib.pyplot as plt
import cv2 # need to install
import sys
import time
from IPython import get_ipython
get_ipython().run_line_magic('matplotlib', 'qt')


def openCamera():
    global camera
    camera = None
    camera = pylon.InstantCamera(pylon.TlFactory.GetInstance().CreateFirstDevice())
    print('Connected to Basler',camera.GetDeviceInfo().GetModelName())
    return camera

def getSnapshot(show = True):
    camera.StopGrabbing() # prevents runtime exception if camera already started
    camera.StartGrabbingMax(1)
    grabResult = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
    img = grabResult.Array
    if show:
        plt.figure()
        plt.imshow(img, cmap='gray')
    return img
    

# show live view from camera at speed for 'limit' seconds
def showLive(limit = 10):
    # import pdb; pdb.set_trace() # debugger
    camera.StopGrabbing() # prevents runtime exception if camera already started
    
    cv2.namedWindow('Live view',cv2.WINDOW_NORMAL)
    cv2.resizeWindow('Live view', 1341,1012)
    cv2.moveWindow('Live view',0,0) # 
    
    go = True
    start_time = time.time()
    print('starting live view for',limit,'seconds...')
    
    while go:
        camera.StartGrabbingMax(1)
        grabResult = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
        img = grabResult.Array
        cv2.imshow('Live view',img)
        cv2.waitKey(1) # need to call this for image to update
        if time.time() - start_time > limit:
            go = False
    print('...stopping live view.')


def closeCamera():
    camera.Close()
    print('Camera closed, you can now open it in Pylon Viewer.')


def configCamera(gain = 0,exposure = 10000):
    camera.Open() # doesn't seem like you need to close it except to use in Pylon
    old_gain = camera.Gain()
    old_exposure = camera.ExposureTime()
    camera.Gain = gain
    camera.ExposureTime = exposure
    print('Gain reset to',gain,'from',old_gain,'.')
    print('Exposure time reset to',exposure/100000,'s from',old_exposure/100000,' s.')


def setROI(offsetX = 0, offsetY = 0, width = 4024, height = 3036):
    camera.Open()
      
    old_offsetX = camera.OffsetX.GetValue()
    old_offsetY = camera.OffsetY.GetValue()
    old_width = camera.Width.GetValue()
    old_height = camera.Height.GetValue()
    
    # go back to full sensor to avoid range errors
    camera.OffsetX.Value = 0
    camera.OffsetY.Value = 0
    camera.Width.Value = camera.SensorWidth.GetValue()
    camera.Height.Value = camera.SensorHeight.GetValue()  
    
    # correct ROI width and x offset to avoid not mult of 4 error
    left_remainder = offsetX % 4
    if left_remainder != 0:
        offsetX_2 = offsetX - left_remainder
        print('Decreased offset to',offsetX_2,'to avoid error.')
    else:
        offsetX_2 = offsetX
    
    width_2 = width + left_remainder
    right_remainder = width_2 % 4
    
    if right_remainder != 0:
        width_3 = width_2 + (4-right_remainder)
        print('Increased width to',width_3,'to avoid error.')
    else:
        width_3 = width_2
    
#    import pdb #@@@
#    pdb.set_trace() #@@@
    
    # set width & height (must be done in a certain order to avoid range errors)
    camera.Width.Value = width_3
    camera.Height.Value = height
    
    # set offsets
    camera.OffsetX.Value = offsetX_2
    camera.OffsetY.Value = offsetY
    
    new_offsetX = camera.OffsetX.GetValue()
    new_offsetY = camera.OffsetY.GetValue()
    new_width = camera.Width.GetValue()
    new_height = camera.Height.GetValue()
    
    print('ROI reset to ',new_offsetX,new_offsetY,new_width,new_height,'from',\
          old_offsetX,old_offsetY,old_width,old_height)
    

# testing


#setROI() # restore defaults
#camera.StopGrabbing() # prevents runtime exception if camera already started
#camera.StartGrabbingMax(1)
#grabResult = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
#img1 = grabResult.Array
#plt.figure(0)
#plt.imshow(img1, cmap='gray')
#
#offsetX = 20
#offsetY = 300
##width = 252
#width = 257 #!!!!!!!!!
#height = 508
#setROI(offsetX,offsetY,width,height)
#
#camera.StartGrabbingMax(1)
#grabResult = camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
#img2 = grabResult.Array
#plt.figure(1)
#plt.imshow(img2, cmap='gray')


#camera.Height.Value = 500
#camera.Width.GetValue()

## camera control
#camera.Open() # call before accessing various params
#camera.AcquisitionFrameRate.GetValue() # get frame rate
#camera.AcquisitionFrameRate.Value = 25 # set frame rate
#camera.Gain() # outputs gain setting
#camera.Gain = 0 # sets the gain (max is 27)
#camera.ExposureTime() # outputs exposure time
#camera.ExposureTime = 10000 # sets exposure time























