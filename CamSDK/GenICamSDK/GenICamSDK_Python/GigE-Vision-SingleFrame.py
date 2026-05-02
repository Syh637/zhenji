import os
import numpy as np
import signal
import cv2

import faulthandler
faulthandler.enable()

from genicam.genapi import EInterfaceType, EAccessMode, TimeoutException, OutOfRangeException
from genicam.gentl import GenericException as GenTL_GenericException
import harvesters
from plyfile import PlyData, PlyElement

# Copy of ENUM from scape_toolbox::CCameraReturnCodes::CODES
SUCCESS = 0
UNKNOWN = 1
TIMEOUT = 2
TRIGGER_NODE_NOT_WO = 3
EMPTY_NAME = 4
GRPC_NOT_VALID = 5
NOT_CALIBRATED = 6

from functools import wraps
import time


def timeit(func):
    @wraps(func)
    def timeit_wrapper(*args, **kwargs):
        start_time = time.perf_counter()
        result = func(*args, **kwargs)
        end_time = time.perf_counter()
        total_time = end_time - start_time
        print(f'Function {func.__name__} Took {total_time:.4f} seconds')
        return result
    return timeit_wrapper

def set_3d_values_without_data_to_nan(input_array):
    # Turn into an array of 3D point arrays.
    temp_array = input_array.reshape(-1, 3).copy()
    # All arrays that is all zero.
    all_zero_condition = np.all(temp_array == 0, axis=1)
    # Make all those NaN values
    temp_array[all_zero_condition] = [np.nan, np.nan, np.nan]
    # Flatten the array again
    return temp_array.flatten()

def fit_intensities_to_8bit(input_array):
    number_of_bins = np.min([np.max(input_array), 4096])
    percentile_95_value = np.percentile(input_array, 95)

    # In which bin does the 95th percentile recide. Only really needed if
    # the resolution of the input is above 12bits
    if number_of_bins == 4096:
        _, bins = np.histogram(input_array, number_of_bins)
        percentile_95_bin = np.digitize(percentile_95_value, bins) - 1
        scaling_factor = 255 / percentile_95_bin
    else:
        scaling_factor = 255 / int(percentile_95_value)

    scaled_input_array = input_array * scaling_factor
    scaled_input_array = np.clip(scaled_input_array, 0, 255)
    scaled_input_array = scaled_input_array.astype(int)

    return scaled_input_array


@timeit
def acquire(device, features, idx):
    global TRIGGER_SOFTWARE, POINTCLOUD_DATA_INDEX, MONO_DATA_INDEX, CONVERSION_FACTOR
    
    buffer = device.fetch(timeout=10)

    print("data size: ",buffer.data_size)
    # Grab component data
    components = buffer.payload.components
    print("Got the following components")
    print(components)
    print("End of components")
    pointcloud_data = components[POINTCLOUD_DATA_INDEX].data
    mono_texture_data = components[MONO_DATA_INDEX].data

    #op data
    #pointcloud payload 
	#0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 ...
	#[float] [float] [float]   [  float  ] [  float  ] [  float  ] ...
    #   x       y        z          x           y           z
    #... ...
    print(f"Recieved {len(pointcloud_data)} point pointcloud ")
	
    #mono image payload
	#0      1     2     3     4     5     6     7     8    ...  22     23 ...
	#uchar uchar uchar uchar uchar uchar uchar uchar uchar ... uchar uchar ...
	#... ...
    print(f"Recieved {len(mono_texture_data)} pixel mono texture ")
    print(mono_texture_data)
    
    ## pointcloud data
    pointcloud_array = np.frombuffer(components[POINTCLOUD_DATA_INDEX].data, dtype=np.float32)
    num_points = len(pointcloud_array) // 3
    points = pointcloud_array.reshape((num_points, 3))
    vertex_data = np.zeros(num_points, dtype=[('x', 'f4'), ('y', 'f4'), ('z', 'f4')])
    vertex_data['x'] = points[:, 0]
    vertex_data['y'] = points[:, 1]
    vertex_data['z'] = points[:, 2]
    vertex_element = PlyElement.describe(vertex_data, 'vertex')
    savePlyName = "remap" + str(idx) + ".ply"
    PlyData([vertex_element]).write(savePlyName)
    
    ## mono8 remap
    image_array = np.frombuffer(mono_texture_data,dtype=np.uint8)
    mono8_image = image_array.reshape((components[MONO_DATA_INDEX].height,components[MONO_DATA_INDEX].width))
    saveImageName = "remap"+str(idx)+".bmp"
    cv2.imwrite(saveImageName, mono8_image)
    
    ## mono12 remap
    #image_array = np.frombuffer(mono_texture_data,dtype=np.uint16)
    #mono12_image = image_array.reshape((components[MONO_DATA_INDEX].height,components[MONO_DATA_INDEX].width))
    #mono16_image = mono12_image << 4
    #saveImageName = "remap"+str(idx)+".bmp"
    #cv2.imwrite(saveImageName, mono16_image)

    sensor_status = features.SensorStatus.value
    has_texture_data = (sensor_status == 1)
    if has_texture_data and len(components) > 2:
        TEXTURE_DATA_INDEX = 2
        texture_data = components[TEXTURE_DATA_INDEX].data
        print(f"Recieved {len(texture_data)} texture data ")
        print(texture_data)
        image_array = np.frombuffer(texture_data,dtype=np.uint8)
        texture_image = image_array.reshape((components[TEXTURE_DATA_INDEX].height,components[TEXTURE_DATA_INDEX].width, 3))
        saveImageName = "texture"+str(idx)+".bmp"
        cv2.imwrite(saveImageName, texture_image)
    
    buffer.queue()

@timeit
def SetSettings(features):
    #node = features.get_node("SinglePatternExposure")
    node = features.get_node("ExposureTime")
    print(f"Current Value {node.value}")
    print(f"Max Value {node.max}")
    print(f"Min Value {node.min}")
    print(f"Setting Value to {10}")
    node.value = 10
    

################## Settings to be used #####################

CTI_FILE = "C:\\Users\\yufei\\Desktop\\GiGe\\System-CTI_0.1.5\\CTI\\ScannerProducerGEV.cti"
SERIAL_NUMBER = "JYS2800002"      ## PIXEL-L mono12
##SERIAL_NUMBER = "CPWCBD0002303004"   ## PRO-WR mono12
##SERIAL_NUMBER = "CPSCBD000"          ## PRO-S mono8
##SERIAL_NUMBER = "CPNCBD0002311017"     ## MINI-I mono8
TRIGGER_SOFTWARE = "SingleFrame"
##TRIGGER_SOFTWARE = "Continuous"

POINTCLOUD_DATA_INDEX = 0
MONO_DATA_INDEX = 1
CONVERSION_FACTOR = 0.001 # The Conversion ratio from scanner units to meters eg. mm to m is 0.001
################## Settings to be used #####################

def main(args=None):
    from harvesters.core import Harvester
    harvester = Harvester()
    harvester.add_file(CTI_FILE,check_existence=True,check_validity=True)
    harvester.update()
    device = harvester.create(search_key={'serial_number': SERIAL_NUMBER})
    
    features = device.remote_device.node_map
    print("TriggerMode BEFORE: ", features.AcquisitionMode.value)
    features.AcquisitionMode.value = TRIGGER_SOFTWARE
    print("TriggerMode AFTER: ", features.AcquisitionMode.value)
    SetSettings(features)

    print("Starting acqusition")
    device.start(run_as_thread=False)
    for i in range(10):
        input("Press Enter grab image " + str(i))
        features.TriggerFrame.execute()
        acquire(device,features,i)

    ##device.stop()
    
        
if __name__ == '__main__':
    main()
