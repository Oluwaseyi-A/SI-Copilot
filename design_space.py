# -*- coding: utf-8 -*-
"""
Created on Sat Nov 8 6:03:51 2025

@author: seyil
"""

import os
import subprocess
# import numpy as np
# import skrf as rf

def designSpace(board_w, board_l, substrate_h, line_w, material, center_freq, folder_dir, ansys_exec):
    
    script_dir = os.path.join(folder_dir, "MicrostripLine_v3.py").replace("\\", "/") # ensure forward slashes for HFSS
    sp_dir = os.path.join(folder_dir, "MicrostripLine_v3.s2p").replace("\\", "/")
    modified_script = os.path.join(folder_dir, "temp.py").replace("\\", "/")
    png_dir = os.path.join(folder_dir, "S_Parameter_Plot.png").replace("\\", "/")
    csv_dir = os.path.join(folder_dir, "S_Parameter.csv").replace("\\", "/")
    
    # Read and modify HFSS script lines
    with open(script_dir, 'r') as file:
        A = file.readlines()

    # Update specific lines with new parameters
    A[23]  = f'					"Value:="		, "{board_w:.15f}mm"\n' # <---------- Is newline needed?
    A[41]  = f'					"Value:="		, "{board_l:.15f}mm"\n'
    A[59]  = f'					"Value:="		, "{substrate_h:.15f}mm"\n'
    A[77]  = f'					"Value:="		, "{line_w:.15f}mm"\n'
    A[96]  = f'					"Value:="		, "\\"{material}\\""\n'
    A[106] = f'		"Frequency:="		, "{center_freq}GHz"\n'
    A[146] = f'oModule.ExportImageToFile("S Parameter Plot1", "{png_dir}", 1992, 818, \n'
    A[153] = (
        "oModule.ExportNetworkData(\"board_l=\\'{:0.15f}mm\\' board_w=\\'{:0.15f}mm\\' line_w=\\'{:0.15f}mm\\' substrate_h=\\'{:0.15f}mm\\'\", "
        "[\"Setup1:Sweep\"], 3, \"{}\", "
        "[1000000000, 1100000000, 1200000000, 1300000000, 1400000000, 1500000000, 1600000000, 1700000000, 1800000000, 1900000000, 2000000000, 2100000000, "
        "2200000000, 2300000000, 2400000000, 2500000000, 2600000000, 2700000000, 2800000000, 2900000000, 3000000000, 3100000000, 3200000000, 3300000000, "
        "3400000000, 3500000000, 3600000000, 3700000000, 3800000000, 3900000000, 4000000000, 4100000000, 4200000000, 4300000000, 4400000000, 4500000000, "
        "4600000000, 4700000000, 4800000000, 4900000000, 5000000000, 5100000000, 5200000000, 5300000000, 5400000000, 5500000000, 5600000000, 5700000000, "
        "5800000000, 5900000000, 6000000000, 6100000000, 6200000000, 6300000000, 6400000000, 6500000000, 6600000000, 6700000000, 6800000000, 6900000000, "
        "7000000000, 7100000000, 7200000000, 7300000000, 7400000000, 7500000000, 7600000000, 7700000000, 7800000000, 7900000000, 8000000000, 8100000000, "
        "8200000000, 8300000000, 8400000000, 8500000000, 8600000000, 8700000000, 8800000000, 8900000000, 9000000000, 9100000000, 9200000000, 9300000000, "
        "9400000000, 9500000000, 9600000000, 9700000000, 9800000000, 9900000000, 10000000000, 10100000000, 10200000000, 10300000000, 10400000000, 10500000000, "
        "10600000000, 10700000000, 10800000000, 10900000000, 11000000000, 11100000000, 11200000000, 11300000000, 11400000000, 11500000000, 11600000000, 11700000000, "
        "11800000000, 11900000000, 12000000000, 12100000000, 12200000000, 12300000000, 12400000000, 12500000000, 12600000000, 12700000000, 12800000000, 12900000000, "
        "13000000000, 13100000000, 13200000000, 13300000000, 13400000000, 13500000000, 13600000000, 13700000000, 13800000000, 13900000000, 14000000000, 14100000000, "
        "14200000000, 14300000000, 14400000000, 14500000000, 14600000000, 14700000000, 14800000000, 14900000000, 15000000000, 15100000000, 15200000000, 15300000000, "
        "15400000000, 15500000000, 15600000000, 15700000000, 15800000000, 15900000000, 16000000000, 16100000000, 16200000000, 16300000000, 16400000000, 16500000000, "
        "16600000000, 16700000000, 16800000000, 16900000000, 17000000000, 17100000000, 17200000000, 17300000000, 17400000000, 17500000000, 17600000000, 17700000000, "
        "17800000000, 17900000000, 18000000000, 18100000000, 18200000000, 18300000000, 18400000000, 18500000000, 18600000000, 18700000000, 18800000000, 18900000000, "
        "19000000000, 19100000000, 19200000000, 19300000000, 19400000000, 19500000000, 19600000000, 19700000000, 19800000000, 19900000000, 20000000000], "
        "True, 50, [\"S\"], -1, 0, 15, True, True, False)"
        "\n" 
        ).format(
            board_l,
            board_w,
            line_w,
            substrate_h,
            sp_dir 
        )
    A[160] = f'		"Freq:="		, ["{center_freq}GHz"],\n'
    A[170] = f'oModule.ExportToFile("S Parameter Plot2", "{csv_dir}", False)'

    # Save the modified script as a new file
    with open(modified_script, 'w') as file:
        file.writelines(A)

    # Run the modified HFSS script
    subprocess.run([
        ansys_exec, #r"C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM\ansysedtsv.exe",
        "-RunScriptAndExit",
        modified_script, #r"C:\Users\seyil\Documents\Ansoft\Tutorials\temp.py"
    ], check=True)
    
    # Load and process S-parameter data
    # network = rf.Network(sp_dir)
    # freq = network.f  # in Hz
    # omega = 2 * np.pi * freq
    # Y = network.y  # Y-parameters (complex 2x2 array)
    # Z = network.z  # Z-parameters (complex 2x2 array)
    # Z12 = Z[:, 0, 1]  # Z12 as a 1D array over frequency
    # Z1 = Z[:, 0, 0] - Z[:, 0, 1] 
    # C = np.imag(1. / (omega * Z12))
    # L = 2 * np.imag(Z1) / omega
    # R = 2 * np.real(Z1)
    
    
if __name__ == "__main__":
    designSpace(20, 40, 1.6, 2.8, "FR4_epoxy", 7, r"C:\Users\seyil\Documents\Ansoft\Tutorials", r"C:\Program Files\ANSYS Inc\ANSYS Student\v252\AnsysEM\ansysedtsv.exe")