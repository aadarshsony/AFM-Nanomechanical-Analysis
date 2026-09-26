'''
06.05.2025 PMA
General NHF to CSV converter, works for
Spec Points (no Repetitions), Grids, Images, WaveMode NMA Data
Can be executed from Visual Studio Code (Run Cell, Ctrl+Enter) -> Requires Jupyter Extension
From CMD-Line: python NHF_to_CSV_v6.py convert "/path/to/file.nhf" ("Export NMA? (y/n)")

Tested with:
# Python 3.11.7
# Nanosurf Studio 9.0 (Fluorine) and higher
'''

#%%
from tkinter import Tk, filedialog
from nanosurf.lib.util import fileutil
import numpy as np
import sys
import datetime
import pathlib
import h5py
import json

class Segment_Info:
    def __init__(self):
        self.segment_config: dict
        self.channel_count: int
        self.channel_list: list
        self.channel_names: list = []
        self.channel_unit: list = []
        self.data_offsets: np.ndarray = None
        self.data_points: np.ndarray = None    

class Measurement_Info:
    def __init__(self, num_segments):
        self.created: datetime.datetime
        self.file_version_major: int
        self.file_version_minor: int
        self.scanhead_type: str
        self.scanhead_serial: str
        self.deflection_sensitivity: float
        self.spring_constant: float
        self.offset_x: None
        self.offset_y: None
        self.size_x: None
        self.size_y: None
        self.points_x: None
        self.points_y: None
        self.rotation: None
        self.segment_count: int
        self.segment_list: list
        self.segment_names: list = []
        self.segment = [Segment_Info() for _ in range(num_segments)]
    

def get_nhf_info(source_file: pathlib.Path):
    
    ### Open file instance ###
    file_path = str(source_file)
    hdf = h5py.File(file_path, 'r')
    first_key = list(hdf.keys())[0]
    measurement = hdf.get(first_key)
    
    ### Check if the file is a valid Nanosurf file ###
    if not measurement:
        print(f"Error: {file_path} is not a valid Nanosurf file")
        return None, None, None
    
    ### Check if the file is a Spectroscopy file ###
    data_type = measurement.attrs.get('group_type')
       
    ### Get number of Spectrscopy Segments ###
    segment_list = [k for k in measurement.keys() if k.startswith('sub')]
    segment_count = len(segment_list)
    
    ### Get measurement info ###
    measurement_info = Measurement_Info(segment_count)
    measurement_info.scanhead_type = "DriveAFM"
    measurement_info.segment_list = segment_list
    measurement_info.segment_count = segment_count
    measurement_info.created = measurement.attrs['created'] 
    measurement_info.file_version_major = int(hdf.attrs['nsf_file_version_major'])
    measurement_info.file_version_minor = int(hdf.attrs['nsf_file_version_minor'])
    
    if measurement_info.file_version_major < 2 and measurement_info.file_version_minor < 3:
        print("This file is not supported by this script. Use Studio 9.0 (Fluorine) or higher.")
        sys.exit(1)
    
    measurement_info.deflection_sensitivity = float(measurement.attrs['spm_probe_calibration_deflection_sensitivity'])
    measurement_info.spring_constant = float(measurement.attrs['spm_probe_calibration_spring_constant'])
    measurement_info.offset_x = float(measurement.attrs['scanner_offset_x'])
    measurement_info.offset_y = float(measurement.attrs['scanner_offset_y'])
    measurement_info.size_x = float(measurement.attrs['rect_axis_range'][0])
    measurement_info.size_y = float(measurement.attrs['rect_axis_range'][1])
    measurement_info.rotation = float(measurement.attrs['rect_rotation'])
        
    ### Get segment info ###
    for seg in segment_list:
        segment = measurement[seg]
        measurement_info.segment_names.append(segment.attrs['segment_name'])
        segment_info = measurement_info.segment[segment_list.index(seg)]
        segment_info.channel_list = [k for k in segment.keys() if k.startswith('data')]
        segment_info.channel_count = len(segment_info.channel_list)
        
        if data_type == 'spectroscopy':
            segment_info.segment_config = json.loads(segment.attrs['segment_configuration'])
        if data_type == 'image_line_based' or data_type == 'wavemode_nma':
            measurement_info.points_x = int(segment.attrs['rect_axis_size'][0])
            measurement_info.points_y = int(segment.attrs['rect_axis_size'][1])
        elif data_type == 'spectroscopy':
            measurement_info.points_x = measurement.attrs['rect_axis_size'][0]
            measurement_info.points_y = measurement.attrs['rect_axis_size'][1]
        
        ## Get channel info ###
        for chan in segment_info.channel_list:
            channel = segment[chan]
            # channel_info = segment_info.channel[segment_info.channel_list.index(chan)]
            try:
                segment_info.channel_names.append(channel.attrs['signal_name'])
                try:
                    segment_info.channel_unit.append(channel.attrs['signal_calibration_unit'])
                except KeyError:
                    print(f"Channel {chan} has no unit")
            except KeyError:
                if channel.attrs['dataset_block_size_type'] == 'point_size':
                    # print(f"Channel {chan} is a point size channel")
                    segment_info.data_offsets = np.cumsum(channel)
                    segment_info.data_offsets  = np.insert(segment_info.data_offsets, 0, 0)
                    segment_info.data_points = np.diff(segment_info.data_offsets)
                else:
                    segment_info.channel_names.append("Unknown")
                    print(f"Channel {chan} has no signal name")
                
    # hdf.close()
    return data_type, measurement_info, measurement
    
    
    # Calculate total number of points across all segments for this curve
    number_of_points = int(sum(segment_info.data_points[i] for segment_info in measurement_info.segment if segment_info.data_points is not None))
    number_of_channels = int(len(measurement_info.segment[0].channel_names))
    
    csv_data = np.empty([number_of_points, number_of_channels])
    csv_data[:,:] = np.nan
    csv_offset = 0

    # iterate through segments
    for seg in measurement_info.segment_list:
        segment = measurement[seg]
        segment_info = measurement_info.segment[measurement_info.segment_list.index(seg)]
        
        # iterate through channel names
        for chan_name_idx, chan_name in enumerate(segment_info.channel_names):
            # Find the channel that matches this name
            matching_channel = None
            
            for chan in segment_info.channel_list:
                channel = segment[chan]
                try:
                    if channel.attrs['signal_name'] == chan_name:
                        matching_channel = channel
                    else:
                        # Skip channels that don't match the signal name
                        continue
                    break
                except KeyError:
                    # Skip channels without signal_name attribute
                    continue
                
            if matching_channel is not None:
                # print(f"Processing channel: {chan_name}")
                # Get Signal Calibration Info
                try:
                    signal_calibration_min = float(matching_channel.attrs['signal_calibration_min'])
                    signal_calibration_max = float(matching_channel.attrs['signal_calibration_max'])
                    type_min = float(matching_channel.attrs['signal_minmax'][0])
                    type_max = float(matching_channel.attrs['signal_minmax'][1])
                    calibration_factor = (signal_calibration_max - signal_calibration_min) / (type_max - type_min)
                except KeyError:
                    signal_calibration_min = -10.0
                    signal_calibration_max = 10.0
                    type_min = 0.0
                    type_max = float(2**32 - 1)
                    calibration_factor = 1.0
                    # print(f"Using Standard Calibration for {chan_name}")
                
                data_offset = int(segment_info.data_offsets[i])
                data_length = int(segment_info.data_points[i])
                csv_data[csv_offset : (csv_offset + data_length), chan_name_idx] = (matching_channel[data_offset : (data_offset + data_length)] - type_min) * calibration_factor + signal_calibration_min
                
            else:
                print(f"No channel found for signal name: {chan_name}")
            
        csv_offset += int(segment_info.data_points[i])
    
    return csv_data

def get_image_data(measurement: h5py.Group, measurement_info: Measurement_Info, seg, chan_name):
    
    # Create a 2D array to hold the image data
    image_data = np.empty((measurement_info.points_x, measurement_info.points_y))
    image_data[:,:] = np.nan
    
    # Get the data for the specified segment and channel
    segment = measurement[measurement_info.segment_list[seg]]
    segment_info : Segment_Info = measurement_info.segment[seg]
    # segment_info = measurement_info.segment[seg]
    matching_channel = None
    
    for chan in segment_info.channel_list:
        channel = segment[chan]
        try:
            if channel.attrs['signal_name'] == chan_name:
                matching_channel = channel
            else:
                # Skip channels that don't match the signal name
                continue
            break
        except KeyError:
            # Skip channels without signal_name attribute
            continue
    
    if matching_channel is not None:
        # Get Signal Calibration Info
        try:
            signal_calibration_min = float(matching_channel.attrs['signal_calibration_min'])
            signal_calibration_max = float(matching_channel.attrs['signal_calibration_max'])
            type_min = float(matching_channel.attrs['signal_minmax'][0])
            type_max = float(matching_channel.attrs['signal_minmax'][1])
            calibration_factor = (signal_calibration_max - signal_calibration_min) / (type_max - type_min)
        except KeyError:
            signal_calibration_min = -10.0
            signal_calibration_max = 10.0
            type_min = 0.0
            type_max = float(2**32 - 1)
            calibration_factor = 1.0
        
        data_length = int(measurement_info.points_x * measurement_info.points_y)
        
        data_offset = 0
        
        # Reshape the data into a 2D array and apply calibration
        reshaped_data = (matching_channel[data_offset:(data_offset + data_length)] - type_min) * calibration_factor + signal_calibration_min
        # Reshape into (points_y, points_x) and then transpose to get (points_x, points_y)
        image_data = reshaped_data.reshape(measurement_info.points_y, measurement_info.points_x)
        
    return image_data

def get_nma_data(measurement: h5py.Group, measurement_info: Measurement_Info, seg, chan_name):
    
    # Get the data for the specified segment and channel
    segment = measurement[measurement_info.segment_list[seg]]
    segment_info : Segment_Info = measurement_info.segment[seg]
    # segment_info = measurement_info.segment[seg]
    matching_channel = None
    
    for chan in segment_info.channel_list:
        channel = segment[chan]
        try:
            if channel.attrs['signal_name'] == chan_name:
                matching_channel = channel
            else:
                # Skip channels that don't match the signal name
                continue
            break
        except KeyError:
            # Skip channels without signal_name attribute
            continue
    
    if matching_channel is not None:
        # Get Signal Calibration Info
        try:
            signal_calibration_min = float(matching_channel.attrs['signal_calibration_min'])
            signal_calibration_max = float(matching_channel.attrs['signal_calibration_max'])
            type_min = float(matching_channel.attrs['signal_minmax'][0])
            type_max = float(matching_channel.attrs['signal_minmax'][1])
            calibration_factor = (signal_calibration_max - signal_calibration_min) / (type_max - type_min)
        except KeyError:
            signal_calibration_min = -10.0
            signal_calibration_max = 10.0
            type_min = 0.0
            type_max = float(2**32 - 1)
            calibration_factor = 1.0
        
        data_length = len(matching_channel)
        data_offset = 0
        
        nma_data = (matching_channel[data_offset:(data_offset + data_length)] - type_min) * calibration_factor + signal_calibration_min
    
    return nma_data

def get_nma_freewave_data(measurement: h5py.Group, measurement_info: Measurement_Info):
    
    dataset_list = [k for k in measurement.keys() if k.startswith('data')]
    matching_channel = None
    
    for chan in dataset_list:
        channel = measurement[chan]
        try:
            if channel.attrs['signal_id'] == 'wavemode_free_wave':
                matching_channel = channel
            else:
                # Skip channels that don't match the signal name
                continue
            break
        except KeyError:
            # Skip channels without signal_name attribute
            continue
    
    if matching_channel is not None:
        # Get Signal Calibration Info
        try:
            signal_calibration_min = float(matching_channel.attrs['signal_calibration_min'])
            signal_calibration_max = float(matching_channel.attrs['signal_calibration_max'])
            type_min = float(matching_channel.attrs['signal_minmax'][0])
            type_max = float(matching_channel.attrs['signal_minmax'][1])
            calibration_factor = (signal_calibration_max - signal_calibration_min) / (type_max - type_min)
        except KeyError:
            signal_calibration_min = -10.0
            signal_calibration_max = 10.0
            type_min = 0.0
            type_max = float(2**32 - 1)
            calibration_factor = 1.0
        
        data_length = len(matching_channel)
        data_offset = 0
        
        nma_data = (matching_channel[data_offset:(data_offset + data_length)] - type_min) * calibration_factor + signal_calibration_min
    
    return nma_data



if __name__ == "__main__":

    root = Tk()
    root.withdraw()

    file_paths = filedialog.askopenfilenames(
        title="Select NHF files",
        filetypes=[("Nanosurf NHF files", "*.nhf")]
    )

    root.destroy()

    if not file_paths:
        print("No files selected.")
        sys.exit()

    print(f"Selected {len(file_paths)} file(s).")

    for file_path in file_paths:

        print("\n" + "=" * 60)
        print(f"Processing: {file_path}")
        print("=" * 60)

        exp_nma = ""

        datatype, measurement_info, measurement = get_nhf_info(
            pathlib.Path(file_path)
        )

        print(f"This is a {datatype} file.")

        nma_cannel_names = [
            'Fast In Deflection (16bit)',
            'NMA Deflection',
            'NMA Deflection Baseline'
        ]
        if datatype == 'spectroscopy':
            num_spec = measurement_info.points_x * measurement_info.points_y
            print(f"Number of Spec-Curves: {num_spec}")
            for i in range(num_spec):
                name = pathlib.Path(file_path).stem
                parent_path = str(pathlib.Path(file_path).parent)+"/"
                print(name + "_Spec{:05d}.txt".format(i))
                f1=open(parent_path + name + "_Spec{:05d}.txt".format(i),"w")
                # f1.write("channel_names = {}\n".format(measurement_info.segment[0].channel_names))
                f1.write("!\n")
                # Write channel names with their units
                channel_header = ""
                for idx, channel_name in enumerate(measurement_info.segment[0].channel_names):
                        
                    # Add comma separator if not the first channel
                    if idx > 0:
                        channel_header += ", "
                        
                    # Extract the unit and format it properly
                    unit =  str(measurement_info.segment[0].channel_unit[idx])
                    channel_header += f"{channel_name} {unit[unit.find('('):unit.find(')')+1]}"

                f1.write(f"{channel_header}\n")
                csv_data = get_spec_data(measurement, measurement_info, i)
                np.savetxt(f1, csv_data, fmt='%.8e',delimiter=',')
                f1.close()
                
        elif datatype == 'image_line_based' or datatype == 'wavemode_nma':
            for i in range(measurement_info.segment_count):
                name = pathlib.Path(file_path).stem
                parent_path = str(pathlib.Path(file_path).parent)+"/"
                segment_info = measurement_info.segment[i]
                
                #for chan_name_idx, chan_name in enumerate(segment_info.channel_names):
                    #if chan_name in nma_cannel_names:
                    #   continue
                    #print(name +  "_" + measurement_info.segment_names[i] + "_" + chan_name + ".txt")
                    #f1=open(parent_path + name + "_" + measurement_info.segment_names[i] + "_" + chan_name + ".txt","w")
                    #f1.write("!\n")
                    #csv_data = get_image_data(measurement, measurement_info, i, chan_name)
                    #np.savetxt(f1, csv_data, fmt='%.8e',delimiter=',')
                    #f1.close()
                    
        if datatype == 'wavemode_nma' and exp_nma == '':
            print('Exporting NMA may take a while...')
            # exp_nma = input('Export NMA Data? (y/n)')
                    
        if datatype == 'wavemode_nma': #and exp_nma == 'y':
            print("Exporting NMA...")
            
            chan_name = 'WaveMode Free Wave'
            print(name +  "_" + chan_name + ".txt")
            f1=open(parent_path + name + "_" + chan_name + ".txt","w")
            try:
                time_shift = float(measurement.attrs['wavemode_free_wave_phase_delay'])
                amp_correction = float(measurement.attrs['wavemode_free_wave_amplitude_correction'])
            except KeyError:
                time_shift = 0.0
                amp_correction = 1.0
            csv_data = get_nma_freewave_data(measurement, measurement_info)
            np.savetxt(f1, csv_data, fmt='%.8e',delimiter=',')
            f1.close()
            
            for i in range(measurement_info.segment_count):
                name = pathlib.Path(file_path).stem
                parent_path = str(pathlib.Path(file_path).parent)+"/"
                segment_info = measurement_info.segment[i]
                
                for chan_name_idx, chan_name in enumerate(segment_info.channel_names):
                    if chan_name in nma_cannel_names:
                        print(name +  "_" + measurement_info.segment_names[i] + "_" + chan_name + ".txt")
                        f1=open(parent_path + name + "_" + measurement_info.segment_names[i] + "_" + chan_name + ".txt","w")
                        try:
                            time_shift = float(measurement.attrs['wavemode_free_wave_phase_delay'])
                            amp_correction = float(measurement.attrs['wavemode_free_wave_amplitude_correction'])
                        except KeyError:
                            time_shift = 0.0
                            amp_correction = 1.0
                        csv_data = get_nma_data(measurement, measurement_info, i, chan_name)
                        np.savetxt(f1, csv_data, fmt='%.8e',delimiter=',')
                        f1.close()
                    
                
        