#%%
from nanosurf.lib.util import nhf_reader, fileutil
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import tkinter as tk
from tkinter import filedialog

def select_multiple_files():
    root = tk.Tk()
    root.withdraw()  # Close the root window
    file_paths = filedialog.askopenfilenames(title='Select NHF Files')  # Open file dialog and select multiple files
    return file_paths


# Use the new function to select multiple files
file_paths = select_multiple_files()

# Iterate through all selected files
for file_path in file_paths:

    ### Open file instance ###
    nhf_file = nhf_reader.NHFFileReader(verbose=True)
    if not nhf_file.read(file_path):
        print("Could not read file")
        exit()
    if nhf_file.version() < (1, 1):
        print(f"Unknown file version: {nhf_file.version()}")
        exit()
    print(f"Found {nhf_file.measurement_count()} measurements in file:")
    print(nhf_file.measurement.keys())

    input_path = Path(file_path)
    name = input_path.stem
    output_dir = input_path.parent

    #This is due to how Nanosurf structures the data, it is stored in the first name.
    measurement_name = nhf_file.measurement_name(0)
    measurement = nhf_file.measurement[measurement_name]

    segment_name_advance = 'Advance to Setpoint 1'
    segment_advance = measurement.segment[segment_name_advance]
    segment_name_retract = 'Retract 1'
    segment_retract = measurement.segment[segment_name_retract]


    #This can be used to display all the available attributes
    #for k in measurement.attribute:
    #    print(k)
    #These below are examples of atributes.
    grid_number_of_columns = segment_retract.dataset_size_x
    grid_number_of_rows =  segment_retract.dataset_size_y
    grid_height = segment_retract.dataset_range_x
    grid_width = segment_retract.dataset_range_y


    #Now we need to iterate through the segments. In a standard spectroscopy there will be only approach, wait, retract, wait, but there could be any number of segments.

    # File structure: 
    # First row x
    # Second row y
    # Then:
    # File 1 Only approach, each column an approach
    # File 2 Only retract each column a retract
    # File 3 Each column an spectroscopy point, approach, then wait, then retract, etc.

    #We start by recovering the x and y data

    D = []
    Z = []



    #We save the x and y data and also initialize the files we will be using for saving.
    f1 = open(output_dir / f'{name}File1-Approach.txt', 'w')
    np.savetxt(f1, np.c_[D], fmt='%1.6g',delimiter='T')
    f1.write("\n")
    np.savetxt(f1, np.c_[Z], fmt='%1.6g',delimiter='T')
    f1.write("\n")

    #f2=open(name+'File2-Retract.txt','a')
    #np.savetxt(f2, np.c_[D], fmt='%1.6g',delimiter='T')
    #f2.write("\n")
    #np.savetxt(f2, np.c_[Z], fmt='%1.6g',delimiter='T')
    #f2.write("\n")


    #%%

    #Now we iterate through the segments.
    dataz=[]
    datadfl=[]
    number_of_datapoints_acquired=[]
    x=getattr(measurement,'segment')#This is a list of the steps in the spectroscopy
    #g, axes = plt.subplots(2)

    Par = measurement.attribute
    print('Deflection Sensitivity = ',1e9*measurement.attribute['spm_probe_calibration_deflection_sensitivity'], 'nm/V') 
    print('Spring Constant(Kc) = ', measurement.attribute['spm_probe_calibration_spring_constant'], 'N/m')


    with open(output_dir / f'{name}File3-Parameter.txt', 'w') as file:
        file.write(str(Par))


    for k in x:
        print(k)
        if k == 'Wait 1':
            continue
        if k == 'Wait 2':
            continue
        if k == 'Retract 1':
            continue

        segment_name = k        
        segment = measurement.segment[segment_name]
        #This below can be used to display all available channels (e.g. Position Z, Deflection, Position_z_min, Timestamp )
        #num_o_channels=segment.channel_count()
        #for m in range(num_o_channels):
        #    channel_name=segment.channel_name(m)
        #    print(channel_name)
        
        #We recover the z and deflection data
        ch_Position_Z=segment.read_channel('Position Z')
        dataz=ch_Position_Z.dataset*1e9 #In nm
        ch_Deflection=segment.read_channel('Deflection')
        deflection = ch_Deflection.dataset
        datadfl=deflection #In V

    
        
        #We recover how many points were recorded in each measurements.
        block_size_id_advance = ch_Deflection.attribute["dataset_block_size_source"]
        number_of_datapoints_acquired = segment.find_dataset_by_attribute_value("dataset_block_size_id", block_size_id_advance)

        #ch_number_of_datapoints_acquired = segment.read_channel('number_of_datapoints_acquired')
        #number_of_datapoints_acquired = ch_number_of_datapoints_acquired.dataset
        sum=0

        
        for m in range(number_of_datapoints_acquired.size):
            sum=sum+number_of_datapoints_acquired[m]
            
        #Now we iterate to for from a 1D array onto a 2D array were the points not measured are shown as NaN (because sometimes we measured 1000 or 980 points in the approach for example).
        a = np.empty([int((max(number_of_datapoints_acquired))),int(2*grid_number_of_columns*grid_number_of_rows)], dtype=np.float64)
        a[:] = np.nan

        u=0
        ini=0
        end=ini+int(number_of_datapoints_acquired[0])-1
        for m in range(grid_number_of_columns*grid_number_of_rows):  
            max_a = int((max(number_of_datapoints_acquired)))
            max_data = int(number_of_datapoints_acquired[m])
            initial = max_a-max_data
            a[initial+1:max_a,u]=dataz[ini:end]
            a[initial+1:max_a,u+1]=datadfl[ini:end]

            
            ####################################################
            u=u+2  
            ini=end+1
            if m<grid_number_of_columns*grid_number_of_rows-1:
                end=ini+int(number_of_datapoints_acquired[m+1])-1
        
        #We save the data of the approach when it appears in the segments     
        if k=='Advance to Setpoint 1':
            np.savetxt(f1, a, fmt='%1.6g',delimiter=',')
            f1.write("\n")
            f1.close()
        # elif k=='Retract 1':
        #     continue
            #np.savetxt(f2, a, fmt='%1.6g',delimiter=',')
            #f2.write("\n")
            #f2.close()
        # Example of saving data using Python's file writing capabilities directly

    # %%
