For ethercat stepper only.     
Not checked.     


If they will not run on this configuration, delete  first <sdoConfig...</sdoConfig> from ethercat-conf.xml and try again.

Might also try to add modes of operation as usual.
<pdoEntry idx="6060" subIdx="00" bitLen="8" halPin="a0-opmode" halType="s32"/>
net X-opmode cia402.0.opmode => lcec.0.0.a0-opmode 
and follow the existing logical pattern
6060, 6860, 7060, 7860
