# 1. Programs created to automate the creation of EtherCAT configuration files.

     
To use the following programs on Windows/Linux, Python 3.14 with tkinter is required. Then Open with …Phyton.    
```sudo apt install python3-full python3-pip python3-dev```
***

<details>
<summary id="1-xml-generator">1. XML Generator</summary>

1.1 Load the .xml ESI file from the manufacturer.   
![1.1](images/1.1.png)
    

1.2 Replace the names of the HAL pins (PDO).    
It replaces the name modes of operation → opmode and a few others; all pin names can be found in the servodriver manual for example: fixed pdo mapping chapter, 6000 group object dictionary. 
![1.2](images/1.2.png)

1.3 Reduce PDOs to CSV or CSP essential.   
Keeps the first output group and the first input PDO, keeps essential PDOs for CSV or CSP mode; in CSV mode target velocity is kept instead of target position for CSP. The text can be edited manually. 
![1.3](images/1.3.png)

1.4 Duplicate the slave.   
Each click duplicates the text </slave... </slave> and increments the slave index in numerical order. 
![1.4](images/1.4.png)
1.5 Save Xml  
         
*To the XML generator and the ethercat-conf.xml file, two additional lines have been added for each slave to clear the SM0/SM1 mailboxes that caused Lichuan to enter the PRE-OP error state. For different drives, these lines are probably not necessary.
```
<syncManager idx="0" dir="out"/>
<syncManager idx="1" dir="in"/>
```
****    
**1.6 If the servo drives are manufactured by a company other than Lichuan, it may be possible to use the Lichuan ESI file to create ethercat-conf.xml  then Refer to the manual or ESI file provided by your servo drive manufacturer and compare the corresponding index numbers:   
    
* Vendor ID.   vid="00000766"pid="00000402"    
* Object Group Number.   
pdo idx="1600"    
* Object number.  
pdoEntry idx="6040" bitLen="16"      
also slave idx="0" type="EK1100"      Modify these values accordingly for the objects you are interested in.   

These changes are supposed to be cosmetic only.    

or take complete configuration and seek for changes only in ethercat-conf.xml
*****
![1.5](images/1.5.png)

</details>

---

<details>
<summary id="2-hal-generator">2. HAL Generator</summary>
2.0 Choose between CSV and CSP mode       
 
![2.0](images/2.0.png)


2.1 Load ethercat-conf.xml   
After loading ethercat-conf.xml, all PDOs available in the selected file will appear, and in the HAL generation window on the right side, the configuration initialization section will appear.
LinuxCNC executes the configuration line by line, initializing modules, setting parameters, and preparing the system for motion control.
Among others, in this line: "loadusr -W lcec_conf ethercat-conf.xml", the PDOs from the file with the prefix lcec will be loaded into the HAL module running in LinuxCNC’s internal memory in real time, where all signal connections between devices and the control system are created. 
![2.1](images/2.1.png)

2.2. load cia402.comp   
The .comp file is parsed into pins and parameters; most of the suggested pins are automatically matched. The pos_scale value should be selected based on the encoder and the stroke per revolution. Additionally, in CSV mode, velo_scale is active and usually has the same value as pos_scale although this is not a universal rule and depends on the specific servo drive and scaling configuration.      
![2.2](images/2.2.png)

2.3. Axis selection    
During selection, a specific machine axis (X, Y, Y2, Z, etc.) is assigned to the selected EtherCAT slave, and parameters common to all axes are set. Based on this, the program automatically connects the selected axis to the appropriate control input. 
The HAL file preview is updated in real time, making it easy to understand which value is responsible for what and how the individual settings are related to each other while changing parameters. 
![2.3](images/2.3.png)

2.4.Save HAL   
![2.4](images/2.4.png)

</details>

---

<details>
<summary id="3-ini-generator">3. INI Generator</summary>

3.1 Load HAL   
The HAL file is treated here as a description of logical connections. In LinuxCNC, an abstract logical model is created that corresponds to how LinuxCNC sees the machine.
Here it is similar, except that the file is only analyzed. The program checks whether the servos share common signals and whether the set of signals is consistent.
The machine moves within a closed space, and homing in this configuration is intended for absolute encoders , which most often use soft limits [MIN_LIMIT] [MAX_LIMIT] often without the use of physical limit switch inputs and I/O modules. For this reason, before using automatic configuration, proper installation of the CIA402 homing component is required.
(linuxcnc-dev, cia402_homecomp.comp, cia402_homecomp.h, basecomp.comp)    


![3.1](images/3.1.png)

 *****    
It is also possible to use incremental encoders and running without absolute features.

*****         
3.2.Gantry mode   
In other words, using two motors in one plane.
After switching to gantry mode, the following arrangement is created:        
`1 : 1                                      Gantry    `       
`Axis X → joint.0                           Axis X → joint.0    `      
`Axis Y → joint.1                           Axis Y → joint.1 , joint.2    `  
`Axis Z → joint.2                           Axis Z →  joint.3    `      
`Axis A → joint.3    `   
And the parameters in [KINS] and [TRAJ] change dynamically and later define the recognition of the mode by LinuxCNC during loading.   
![3.2](images/3.2.png)

3.3.Save INI   
![3.3](images/3.3.png)

</details>

---

<details>
<summary id="4-dosstyle--utf-8-lf-converter">4. DosStyle → UTF-8 LF Converter</summary>

4.1 When files are saved in the programs presented above on Windows, DosStyle line endings are created. It is enough to enable the Converter, enter the given folder with the files, or load the files individually, or paste the file path, and press convert. 
![4.1](images/4.1.png)

</details>

***   
   

# 2. From LinuxCNC 2.9.8 Debian 13 Installation via EtherCat Master to the First Motor Movement    
        
      
 
<details>   
<summary id="1.-LinuxCNC-Installation">1. LinuxCNC Installation</summary>    
  
    
1.1 The installation applies to LinuxCNC 2.9.8 Debian 13 Trixie      
Download the image:        
https://www.linuxcnc.org/iso/linuxcnc_2.9.8-amd64.hybrid.iso     
Mount the ISO to a pendrive, e.g., using the Rufus program    
      
1.2 If Linux will be a second system, you can first create unallocated space on the disk in Windows:       
- Press Win + X and select Disk Management.    
- Shrink the partition (if you want to keep data)   
- In the Disk Management window, find the partition you want to shrink.    
- Right-click it and select Shrink Volume.      
- Enter by how many MB you want to shrink the partition     
– that much space will become unallocated.   
Click Shrink.     
         
1.3 Change the boot order in BIOS to set the pendrive as first.    
After booting from the pendrive, select install LinuxCNC   
Manual disk selection     
Partition selection: one EFI system partition is required, a swap partition 4–16 GB, and an ext4 partition with the mount point /     
Use as: EFI system partition     
Use as: swap partition 4–16 GB       
Use as: ext4 partition with mount point /     
*If you have a Legacy BIOS, the system installs using the disk's MBR, and no EFI partition is created         
*If the EFI partition already exists, select use as system partition and do not format.   
*The EFI partition must contain a Debian entry for the system to boot from the disk    
     
1.4 If GRUB does not want to install, choose Finish without a bootloader   
However, in this situation, leave the pendrive so that Linux can boot again.   
And select at the top: Live System   
   
For BIOS UEFI:      
To install GRUB via the Internet        
     
1.5 In Live Linux    
connect to the Internet via the toolbar.    
     
![b1.5](images/b1.5.png)      
         
    
1.6 Mounting and operating on system partitions to add an entry to EFI    
Check the partitions:     
lsblk -f    

![b1.6](images/b1.6.png)        
   
Mount the EFI partition and the /ext4 partition by their names, in this case:    
```sudo mkdir -p /mnt```       
```sudo mount /dev/nvme0n1p7 /mnt/```           Partition /EXT4   
```sudo mkdir -p /mnt/boot/efi```         
```sudo mount /dev/nvme0n1p1 /mnt/boot/efi```   Partition  EFI      
        
Mount the system directories in order:    
```sudo mount --bind /dev  /mnt/dev```    
```sudo mount --bind /proc /mnt/proc```    
```sudo mount --bind /sys  /mnt/sys```    
```sudo mount --bind /run  /mnt/run```    

 Bind internet to partitions:      
```sudo mkdir -p /mnt/etc```      
```sudo mount --bind /etc/resolv.conf /mnt/etc/resolv.conf```       
Check internet:      
```ping -c 3 deb.debian.org```  
    
Now GRUB installation:    
Enter Debian (ch root)      
```sudo chroot /mnt```     
The prompt should appear as: root@debian:/#     
     
Install GRUB       
```apt update```      
```apt install grub-efi-amd64 efibootmgr```       
      
Install GRUB to EFI:     
```grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=Debian```     
     
Optional, Generate the menu    
```update-grub``` 
         
Exit and clean up   
```exit```    
```sudo umount -R /mnt```  
      
```reboot```    
     
Now the entry in EFI (/boot/efi/EFI/Debian/) has already been created, Linux will boot normally.     
End of installation – remove the pendrive; at startup, you can access the boot manager by pressing, e.g., F7, depending on the BIOS.     

*If it's a Legacy BIOS, the commands are as follows:    
Mount the / partition (EXT4) by its device name, in this case:     
```sudo mkdir -p /mnt```
```sudo mount /dev/nvme0n1p7 /mnt```      

Bind the system directories one by one:    
```sudo mount --bind /dev  /mnt/dev```    
```sudo mount --bind /proc /mnt/proc```     
```sudo mount --bind /sys  /mnt/sys```     
```sudo mount --bind /run  /mnt/run```      

Bind internet to partition:     
```sudo mkdir -p /mnt/etc```    
```sudo mount --bind /etc/resolv.conf /mnt/etc/resolv.conf```     
       
Enter Debian (ch root)      
```sudo chroot /mnt```      
    
Install GRUB to the MBR of the entire disk (replace nvme0n1 with your disk's device name):         
```apt update && apt install -y grub-pc && grub-install /dev/nvme0n1 && update-grub```       
      
      
Optionally, regenerate the GRUB menu:              
```update-grub```    
Exit and clean up                       
```exit```    
```sudo umount -R /mnt```     
```reboot```     
     
</details>    

</details>    

---
       
<details>     
<summary id="2.-Preparing-the-System-for-EtherCAT">2. Preparing the System for EtherCAT</summary>    
     
2.1 Start the system     
2.2 Network card configuration     
Click on the network settings in the top right corner.     
Change the first 2 tabs, disable the rest    
     
![b2.2](images/b2.2.png)  
    
![b2.3](images/b2.3.png) 
     
2.3 Disable NETWORKMANAGER for the network card so that EtherCAT has exclusive access.     
Find the name of the card:            
```ip link```   
     
![b2.1](images/b2.1.png)     
    
Disable the Manager, replace enp3s0 with your own card name:     
```sudo nmcli device set enp3s0 managed no```    
Check if it has been unmenaged:       
```nmcli device status```     
          
2.4 System update         
```sudo apt update```     
```sudo apt upgrade```   
Continue? [Y/n] y    
               
2.5 Git installation       
```sudo apt update```     
```sudo apt install git```     
```git --version```    
         
</details>    

---

<details>      
<summary id="3.-EtherCAT-Master-Installation">3. EtherCAT Master Installation</summary>     
      
   Preparing the system for EtherCAT     
         
```sudo apt update```     
```sudo apt install  linuxcnc-ethercat```     
     
3.1 Check the MAC address of the network card     
```ip a```     
Then fill in     
 ```sudo geany /etc/ethercat.conf```     
      
 MASTER0_DEVICE="................"    
 DEVICE_MODULES="generic"     
   
And save and close.     
       
         
3.2 First EtherCAT startup, step by step:        
```sudo systemctl enable ethercat.service```        
```sudo systemctl start ethercat.service```       
```sudo systemctl status ethercat.service```       
```sudo chmod 666 /dev/EtherCAT0```       
      
3.3 Grant permission for EtherCAT Master at system startup         
```sudo geany /etc/udev/rules.d/99-ethercat.rules```          
Paste:        
```KERNEL=="EtherCAT[0-9]", MODE="0777"```         
Save and close.    
then type    
```sudo udevadm control --reload-rules```         
Restart the computer        
      
  
</details>  

---

<details>     
     
<summary id="4. Connecting servo drivers">4. Connecting servo drives</summary>           
       
At this stage, you can connect the EK1100 and the servo drivers to power, connect to the network card:    
Reset any errors on the servo drivers if they occur, according to the user manual.   
Then check:    
```sudo ethercat master```     
```sudo ethercat slaves```     
```uname -a```   
```latency-histogram```    
     
 ![b4.2](images/b4.2.png)     
        
After testing     
If the servo drivers are in the PREOP state, you can de-energize them:       
 ```sudo ethercat states INIT```      
 and turn off the power         
   
</details>  

---

<details>     
     
<summary id="5. Connecting network card to EtherCAT master">5. Connecting network card to EtherCAT master</summary>   
     
The network card can be connected to the EtherCAT master if it is recognized by it.      
Supported cards are mainly Intel with the igb  igc 1000 or 1000e driver.       
This ensures greater compatibility with real-time operations and allows the card to work exclusively under the control of EtherCAT.     
       
Checking the type of network card driver in the Kernel.        
```sudo apt update```       
```sudo apt install ethtool```       
Find the name of your card          
```ip a```      
     
![b.7.1](images/b.7.1.png)   
        
and replace the name enp3s0 with your own         
```sudo ethtool -i enp3s0```         
Network card model     
```lspci -nn | grep -i ethernet```     
       
![b7.2](images/b7.2.png)          
        
If the network card driver is named igb, igc, 1000, 1000e, or any of the others listed in ethercat.conf, we will try to connect it to the master instead of using the generic mode.     
       
```sudo geany /etc/ethercat.conf```    
   
In this case, replace generic with:    
    
DEVICE_MODULES="igb"    
      
Save and close    
        
```sudo systemctl stop ethercat```     
```sudo systemctl start ethercat```    
     
We check whether the card is Native/attached   
     
![b7.3](images/b7.3.png)         
     
If not, return to ethercat.conf and save generic again.     


 </details>

---

<details> 
   
            
<summary id="6.-Cia402.comp-Installation">6. Cia402.comp Installation</summary>     
        
```mkdir -p ~/dev```      
```cd ~/dev```     
```git clone https://github.com/dbraun1981/hal-cia402```        
```cd hal-cia402```      
```sudo halcompile --install cia402.comp``` 

</details>    

---
      
<details>        
      
<summary id="7.-Custom-Homing-Installation">7. Custom Homing Installation</summary>     
  
   
Install LinuxCNC source repositories      
```git clone https://github.com/LinuxCNC/linuxcnc.git linuxcnc-dev```        
    
then copy homecomp:   
```cd ~/dev```      
```git clone https://github.com/rodw-au/cia402_homecomp```      
     
5.1 Now you need to replace one line.     
Without terminal Browse through the folders and find this file:     
/home/..../linuxcnc-dev/src/emc/motion/homing.c And copy its exact path      
     
       
Then enter the folder /home/dev/cia402_homecomp,     
      
![b5.1](images/b5.1.png)    
     
Open the file cia402_homecomp.comp     
      
Find this line and replace it with your own path      
#define HOMING_BASE home/..../linuxcnc-dev/src/emc/motion/homing.c          
and save      
        
Open a new terminal and enter:     
```cd ~/dev/cia402_homecomp```     
       
```sudo halcompile --install cia402_homecomp.comp```     
     
At a later stage, make sure that such an entry exists in the INI file    
[EMCMOT]      
HOMEMOD = cia402_homecomp      
     
End    
At this stage, all necessary components have been installed       
   
</details>   

---
     
<details>     
     
<summary id="8.-Starting-LinuxCNC-GUI">8. Starting LinuxCNC GUI</summary>     
           
Enter in the terminal:    
```linuxcnc```     
Open the simulation, e.g., SIM Axis      
This will create the folders where we will copy the configuration.    
Close it    
      
Create your own configuration using generators or copy a ready-made one for Lichuan LC-E servos     
e.g., from my GitHub    
https://github.com/szolkaa/Automatic-linuxcnc-config-generators-for-ethercat    
Enter the folder linuxcnc/config/          
Paste the entire configuration folder containing the hal, ini, and xml files there.    
      
Before the first LinuxCNC startup, you can check if the memory segments are clean.    
To avoid such errors:      
rtapi_shmem_new failed due to shmget(key=0xacb572c7): Invalid argument    
lcec_conf: ERROR: couldn't allocate user/RT shared memory   
  
check shared memory: ```ipcs -m```         
Find locked segment and delate: ```sudo ipcrm -m 196654```     

Example:      
![11](images/11.png)     
.    
.     
. ***Restart computer***      
. ...........................................................................................  
.       
.       
.    
.         
Alright, let’s start:          
```linuxcnc```      
Choose a config…   
      
After starting the program, the Ethernet cable can be connected and the servos powered on.     
      
![b6](images/b6.png)       
    
  
----------------------
    

</details>

---
    
<details>     
     
<summary id="9-machine-coordinate-system">9. Machine Coordinate System (MCS)</summary>    
 *          
             
In the custom homing component configuration, the Machine Coordinate System (MCS, G53) is established and based on the value 0 of each absolute encoder in the motor.    
When two motors operate together in the same plane, before homing in jog mode they should be set to the same encoder position—preferably each at 0.00,        
because the second motor Y2, will try to drastically align its position with the first Y.     
Only after that, Home Axis should be activated.     
       
```It should also be remembered not to operate without Home Axis,```    
because the soft limits are disabled and it is possible to move beyond the allowed area up to the first physical obstacle.        
Jog mode without Home Axis is intended only for safely retracting, for example, a tool from the material workspace.        
        
Before installing the motors, homing to 0 or reseting absolute encoder to 0 must be performed .       
         
Open tab MDI[F5]:     
```G53 G0 Z0```      
then:       
```G53 G0 X0 Y0```        
or:       
```G53 G0 X0 Y0 Z0```       
     
          
The easiest way is to reset absoulte encoder position directly on servodrive settings according to manual or turn the nut on the screw close to one end, and when the encoder is at position 0, connect the ball screw to the motor.     
         
 Set in hal file resolution and desired movement direction of the screw by adding '-' to each joint, for example:    
```setp cia402.0.pos-scale 1677721.6``` or ```setp cia402.0.pos-scale -1677721.6```          
    
Then measure how much safe travel remains to the end of the screw, and set these values in the INI file, depending on the direction of the screw, for example:         
```      
  MIN_LIMIT = -1       
 MAX_LIMIT = 545
```

</details>   

--- 
       
<details>        
         
<summary id=10. Work Coordinate System (WCS)>10. Work Coordinate System (WCS)</summary>           
       
WCS G54 is a work coordinate system set relative to the workpiece.      
It allows you to define the workpiece zero point (0,0,0) and perform tool movements relative to it.       
The same point is defined in the CAM program; usually, the corner, center, or a hole on the top surface of the raw material is chosen.      
      
The basic method for defining the workpiece zero point is to directly position the tool tip in the X and Y planes above the physical material at the location specified in the CAM program,      
and then move the Z axis downward.       
Sometimes a small gap between the tool and the surface is used, e.g., using a sheet of paper, and the paper thickness is taken into account during the touch off.       
      
For each axis, select touch off P1 (G54)=0. This assigns the current XYZ axis positions to the WCS.       
       
![wcs](images/wcs.png)         


</details>   

--- 

<details>
<summary id="11-ethercat-solutions">11. Some EtherCAT Solutions</summary>

11.1**Solving the problem related to the preop+error state during GUI startup and failure to enter Operational mode.**       
       
After connecting the LC10E drive before starting LinuxCNC, the drive did not transition to OP but remained in PREOP or SAFEOP+ERROR. The logs showed, among others:       
- Timeout after 10000 ms while setting state OP,            
- 0x001A "Synchronization error" and 0x001B "Sync manager watchdog",        
- Invalid data size 2 at uploading SDO 0x1702:01 and 0x1B02:01.         
When the drive was switched on after LinuxCNC had started, it transitioned to OP without any problems. The same drive worked correctly with a standard PLC.       
       
**2. Background: What is SII?**       
       
SII (Slave Information Interface) is data stored in the EEPROM memory of every EtherCAT device, a kind of "business card" of the drive. The IGH Master can read it immediately        after the bus starts, before it begins configuring the device. It contains:           
- Identification: Vendor ID (0x766 = Lichuan), Product code (0x402), revision, name ("LC10E_V1.04").       
- Mailbox configuration: addresses and sizes (RX 0x1000/128, TX 0x1100/128) and protocol (CoE).      
- Sync Managers: addresses, lengths and modes of SM0–SM3 (SM0/SM1 are used for the mailbox, SM2 for data from the master to the drive, SM3 for data from the drive to the master).      
- PDO list: which PDOs the drive has, how many entries they contain, and which SM they are assigned to.       
- Texts: PDO names and device name.          
       
      
**Mailbox SM0/SM1:**       
- Reading servo drive parameters.       
- Changing drive settings.     
- Configuring PDO mapping.      
- Reading errors and diagnostic information.      
- Sending commands using CoE (SDO).       
      
SII roughly corresponds to what the manufacturer describes in the ESI (XML) file, except that it is stored in the EEPROM inside the device itself, so the master does not need   any file. IgH uses the SII to build the default drive configuration.        
     
3. **Root Cause**      
An error in the drive's SII. The manufacturer assigned PDOs 0x1B01–0x1B04 (TxPDO) and 0x1701–0x1705 (RxPDO) to SM0, i.e. to the mailbox, to which PDOs cannot be assigned.       

**Sequence of Events:**        
         
When the drive is connected at startup, IgH scans it and takes these PDOs from the SII as the default configuration.      
      
Reading their mapping via CoE did not complete successfully: the drive returns only 2 bytes in objects 0x1702:01 and 0x1B02:01 instead of the 4 bytes required by the standard.   IgH rejects this response, so the PDO list from the SII remains in use.          
       
The master sums all these PDOs in SM0 and builds a 196 B domain (LWR type, WC 1) instead of the correct 18 B (7 B in SM2 + 11 B in SM3, LRW type, WC 3).       
          
The drive does not receive the correct SM2/SM3 configuration, remains in SAFEOP, and then reports synchronization and watchdog errors.       
       
When the drive was not present at startup, the master did not scan it and used the configuration from the XML file instead. As a result, the domain had 18 B and the drive      successfully transitioned to OP.      
     
Differences between a hardware PLC (Programmable Logic Controller) and LinuxCNC:     
       
A hardware PLC works because it configures PDOs via CoE (0x1C12/0x1C13) and does not use the PDO list from the SII.     
       
CANopen over EtherCAT (CoE) is a communication mechanism that, unlike the approach used by LinuxCNC, allows a PLC to read and write EtherCAT device parameters using objects     stored in the so-called Object Dictionary.       
     
When starting up a device, the PLC can independently configure which data will be exchanged between the controller and the device.     
       
**Solution:**       
Empty SM0 and SM1 entries were added for each slave in ethercat-conf.xml to clear the incorrect assignment on the master side:       
```xml
  <syncManager idx="0" dir="out"/>
  <syncManager idx="1" dir="in"/>
```    
In the following way:
```xml
<slave idx="1" type="generic" vid="00000766" pid="00000402" configPdos="true">
  <dcConf assignActivate="0x0300" sync0Cycle="*1" sync0Shift="0"/>
    <syncManager idx="0" dir="out"/>
  <syncManager idx="1" dir="in"/>
  <syncManager idx="2" dir="out"> ... PDO 0x1600 ... </syncManager>
  <syncManager idx="3" dir="in"> ... PDO 0x1A00 ... </syncManager>
</slave>
```

After this change, the drive transitions to OP even when it is connected before LinuxCNC starts.       
         
Key Commands:        
```ethercat domains -v``` It showed a 196 B domain and SM0 as an output.        
```ethercat pdos -p 1``` It showed nine "additional" PDOs in SM0.             
Read SII (```ethercat sii_read -p 1```) And the category analysis script confirmed that PDOs 0x1B01–0x1B04 and 0x1701–0x1705 are assigned to SM0 in the SII.        
       
     
```ethercat sii_read -p 1 > /tmp/sii.bin
python3 - <<'EOF'
import struct
d = open('/tmp/sii.bin','rb').read()
p = 0x80
while p + 4 <= len(d):
    t, n = struct.unpack_from('<HH', d, p)
    if t == 0xFFFF: break
    body = d[p+4:p+4+2*n]
    if t == 0x29:
        for i in range(0, len(body), 8):
            a, l, c, s, e, ty = struct.unpack_from('<HHBBBB', body, i)
            print(f"SyncM{i//8}: addr 0x{a:04x} len {l} ctrl 0x{c:02x} en {e} type {ty}")
    elif t in (0x32, 0x33):
        q = 0
        while q + 8 <= len(body):
            idx, ne, sm = struct.unpack_from('<HBB', body, q)
            print(f"{'Tx' if t==0x32 else 'Rx'}PDO 0x{idx:04x}: SM{sm}, {ne} entries")
            q += 8 + 8*ne
    else:
        print(f"category 0x{t:04x}, {n} words")
    p += 4 + 2*n
EOF
```

      
       
            
11.2 Choosing Between CSV and CSP Mode           
           
 
**CSP: LinuxCNC commands position, and the position loop runs on the drive**    
      
- LinuxCNC, usually directly from the trajectory planner, sends the target position to the drive on every cycle.    
- The drive runs its own velocity and current loops, and usually also the position loop, depending on the implementation. Some drives in CSP mode receive only the target position and add their own position controller, which can be enhanced with feed-forward.      
- Positioning stiffness and accuracy depend mainly on the drive.      
- The drive has direct access to the encoder, and its current and velocity loops run at 8-20 kHz (the position loop is usually somewhat slower, a few kHz), so the feedback is not affected by PC jitter.    
   
**Disadvantages:**   
  
- Limited influence over position-loop dynamics if the drive has a weak position controller or not optimal firmware in the servo drive with LinuxCNC.     
- Tuning is performed in the drive or in the manufacturer's software, not in HAL or the INI file.     
- The following error is calculated on the drive side, and LinuxCNC sees it only indirectly. Without any tuning, `joint.0.f-error` can be several millimeters because of dynamic lag, meaning the actual position is shifted in time relative to the commanded position.       
     
    
[Machine ==> Hal Scope]        
![5.2](images/5.2.png)
      
   
       
**CSV: LinuxCNC commands velocity, and the position loop runs in the PID controller on the PC**     
 
- The position loop is implemented as a PID controller in LinuxCNC: `pid.N.command` is the commanded position, the feedback is the encoder position received via PDO, and the output is the commanded velocity sent to the drive as the target velocity.    
- The drive handles only the velocity and current loops.   
- You have full control over tuning in HAL (P, I, D, velocity FF1, acceleration FF2, bias, deadband and integral limits).   
- You can easily add filters, compensations, etc.   
- With drives that have a poor or unknown position loop, this often produces better results.   
     
**Disadvantages:**    
    
- Performance depends on servo-thread jitter and communication delays. The position loop runs at the EtherCAT cycle rate (1 ms is typical, i.e. 1 kHz), which is slow compared with the 8-20 kHz current and velocity loops in the drive.      
- These delays limit the maximum achievable loop gain, so dynamic stiffness may be lower than in CSP mode, where the position loop runs locally on the drive.    
   
Even so, with CSV the following error can reach satisfactory values of around 0.02 mm at its peak with only basic tuning (P and FF1), which is already included in the HAL files `Config-files-linuxcnc/CSV_mode/ as      
```
setp x-pid.Pgain 10
setp x-pid.FF1 1
```      
11.3 Exampe tuning g-code            
Jog and Set program starting point G54 by Clicking touch off for each axis.      
Then, set the travel distance in the G-code according to the soft limits (e.g. X170 and X-170), save the file as .ngc, and open it in the LinuxCNC GUI.      
    
```
G21                         (Metric units: mm)

G54                         (Select work coordinate system G54)

G90                         (Absolute positioning)

G1 X0 Y0 Z0 F300            (Move to G54 origin: X0 Y0 Z0)

G91                         (Relative positioning)

o100 repeat [20]            (Repeat the following sequence 20 times)
   G1 X170 F3000            (Move X axis +170 mm at 3000 mm/min)
   G1 X-170 F3000           (Move X axis -170 mm at 3000 mm/min)
o100 endrepeat              (End of repeat loop)


M2                          (End of program)
```

If you want to stop the G-code before it finishes, slowly move the Feed Override slider down to 0, then press the GUI Power button.       

        
        
     
            
</details>         
   
---   
         
 # 3. Lichuan Guide.           
<details>            
    

              
            
<summary id=1. Basic Servo Drive Commands>1. Basic Servo Drive Commands</summary>                
    
1.1.Fault reset     
```P0D.01 = 1```     

1.2. Encoder type selection      
If the absolute position is not read after restart:           
```P02.01 = 0```   incremental encoder,   
``` P02.01 = 1```   absolute encoder             
        
Used only when needed / clears all settings:      
1.3. Software reset           
```P0D.00 = 1```          
1.4. Parameter initialization     
```P02.31 = 1```       
          
Absolute Encoder reset or error 731    
1.5.  reset fault          
```P0D.20 =1```        
Reset fault and zero the encoder     
```P0D.20 =2``` , along with ```P0D.01 = 1```          



the servodriver is capable to run two servomotors at the same time.        
When using different servo motors on the same drive or random changing settings, communication problems may occur. In this case, the status of parameter P00.00 should be checked;    
entering the motor number may be attempted.         
1.7. ```P00.00 = 22061``` or ```P00.00 = 22060``` If it does not work, the initial value should be entered back.         
         
            
</details>         
   
---   
         
        
<details>        
           
<summary id=2. Digital inputs/outputs DO/DI>2. Digital inputs/outputs DO/DI</summary>     
    
    

2.1. Digital inputs/outputs DO/DI      
DI/DO ports are electronic control inputs and outputs for signal flow: DI receives a signal from an external circuit,     
while DO enables or disables current flow e.g. between DO2A and DO2B in the connected circuit according to the state set by the servo drive.       
    
2.2. The brake is released during the servo enable time 88rn, or by directly supplying 24V power to the brake coil.     
Connecting the servo motor brake through DO2A/DO2B: set ```P04.04 = 9```  then servodriver will adapts a breake behavor for DO2A/DO2B.  
A relay is required for the servo motor brake, for example: PHOENIX CONTACT 2903370      
       
The connection path is as shown in the manual:     
FIRST CIRCUIT: 24V+ POWER SUPPLY --> RELAY INPUT 11 --> RELAY OUTPUT 14 --> + SERVO BRAKE --> - SERVO BRAKE --> POWER SUPPLY 0V-     
SECOND CIRCUIT: 24V+ POWER SUPPLY --> DO2A INPUT --> DO2B OUTPUT --> RELAY INPUT A1 --> RELAY OUTPUT A2 --> POWER SUPPLY 0V-      

![breake](images/breake.jpeg)            

   
</details>            

   
---   
              
        
<details>        
           
<summary id=3. tuning parameters>3. tuning parameters</summary>       
           
In CSP mode, parameter        
```P0C.13``` (Whether the communication write function code value is updated to EEPROM) set to 1.           
```P08.19``` – Speed Feedforward Gain to 100         
          
```P09.00``` (Self-Adjustment Mode) must be set to 1.to enable dynamic adjustment of the gain loop parameters.       
         
(```parameter P09.00 set to 1 enables P09.01```)         
      
After that, you can adjust parameter P09.01 (Group 1 Rigidity Level Selection). Changing its value dynamically adjusts the following gain loop parameters:     
- ```P08.00``` – Speed Loop Gain         
- ```P08.01``` – Speed Loop Integration       
- ```P08.02``` – Position Loop Gain        
        
For reasons that are still unclear, the following error in CSP (Cyclic Synchronous Position) mode increases proportionally with feed velocity, indicating a dynamic lag in the control system.      
The relationship between the following error and feed velocity corresponds to an equivalent time delay of approximately 25 ms.                  
Following Error = Feed Velocity × Equivalent Time Delay     50 mm/s × 0.025 s = 1.25 mm  
         
This suggests that there may be another factor in the control system overriding or limiting the effect of the target position and speed feedforward, preventing them from functioning as expected.       
```Until this issue is resolved, CSV mode is recommended.```    
          
then FERROR parameters must be configured for each axis in the LinuxCNC INI file.         
Since Lichuan servo drives do not provide STO (Safe Torque Off), the following error limit can serve as an additional software-based collision protection mechanism.       
If a collision occurs and the following error exceeds the configured limit,         
LinuxCNC will trigger a Following Error fault and disable the servo drives through the amplifier enable signals,       
eg.    
```FERROR = 0.2```      
```MIN_FERROR = 0.2```                
       
the following parameters can still be configured manually:          
      
```P08.15``` – Load Inertia Ratio      
Default value: 1     
safe value: 1.5    
   
```P08.19``` – Speed Feedforward Gain    
Default value: 0   
Recommended value: 100    
   
```P09.01``` – Rigidity Level Selection   
Default value: 12   
Recommended range for belt-driven systems: 8–15   
Recommended range for ball-screw-driven systems: 15–20   
   
  
     
</details>   
 
***


  





* The XML generator's parser complies with the ETG.2000 schema.
         
**To the XML generator and the ethercat-conf.xml file, two additional lines have been added for each slave to clear the SM0/SM1 mailboxes that caused Lichuan to enter the PRE-OP error state. For different drives, these lines are probably not necessary.
```
<syncManager idx="0" dir="out"/>
<syncManager idx="1" dir="in"/>
```

* With basic drives that have a weak or unknown position loop , where the firmware itself before releasing has not been check and optimalized to work with linuxcnc, with occuring dynamic position lag, CSV mode helps avoid large joint.0.f-error -following errors because the position loop is implemented on the LinuxCNC side, using a PID controller.         

* Last stege Proposed configuration in ini generator and also 3 homing Cutom joints in hal generator is for absolute encoders with use of softlimits therefore before using automatic configuration, proper installation of the CIA402 homing component is required.     
Then the homing works on the principle of Feedback mirroring – 'pos_fb' reflects 'pos_cmd'.        
It is also possible to operate motors equipped with incremental encoders using the proposed configuration. However, after restarting the GUI, the displayed motor position will be read as 0.000, regardless of the axis's actual physical position.
Incremental encoders are optionally used in spindles or rotary axes.

https://www.youtube.com/@gitszolkaa       
    

<a href='https://ko-fi.com/U4N62D1S8F' target='_blank'><img height='36' style='border:0px;height:36px;' src='https://storage.ko-fi.com/cdn/kofi3.png?v=6' border='0' alt='Buy Me a Coffee at ko-fi.com' /></a>


