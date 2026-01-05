# -*- coding: utf-8 -*-
"""
Created on Wed Oct 16 12:08:45 2019

@author: Kayserlab
"""

## Method 1:
#pickle_path = r'C:\Users\Kayserlab\Desktop\data\keep\20191015131518'
#file =open(pickle_path+'\exp_pickle.pckl','rb')
#data = pickle.load(file)
#key = data[-1]
#timestamps = data[0]
#act_all = data[1]
#stim_frames = data[2]


# Method 2:
# regenerating saved varables from the pickle
import pickle
pickle_path = r'C:\Users\Kayserlab\Desktop\2020_testing\20201112154355_noname'
file =open(pickle_path + '\exp_pickle.pckl','rb')
data = pickle.load(file)
key = data[-1]
for entry in range(len(key)-1):
    exec(key[entry] + " = data[entry]")