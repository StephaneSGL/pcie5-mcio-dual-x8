# NVIDIA Blackwell GPUs on an AMD Ryzen 9000 desktop

This design takes two PCIe x8 links from one processor-connected x16 slot. It targets a desktop with an AMD Ryzen 9000 series CPU and two NVIDIA Blackwell PCIe graphics cards. The motherboard and its installed firmware must expose x8/x8 bifurcation on the selected slot. Check its lane-sharing table with the intended M.2 and expansion slots populated.

Choose graphics cards whose slot power requirements fall within the riser’s tested electrical limits. The Revision A power budget uses a 70 W graphics card as its worked example. Higher-power cards require their own power and thermal assessment. Connect any auxiliary GPU power leads specified by the card manufacturer directly to the PSU. Check mechanical clearance and airflow for both cards. [Riser power design and load-test procedure](../recepteur/Etat_recepteur.txt)

## Checking a prototype

Qualify the riser power rails under load before inserting either GPU. With the system powered off, install the host and risers, connect the two MCIO cables and the two riser power feeds, and fit the GPUs. Select x8/x8 in the motherboard firmware.

On Linux, use `lspci -t` and `lspci -D` to identify both GPUs and their upstream ports. While both GPUs are transferring data, inspect `LnkCap` and `LnkSta` for each device and port with `lspci -vv -s <address>`. For Gen5-capable cards the design target is 32 GT/s at x8 on both links simultaneously. Check PCIe AER error counters and repeat after a restart. Idle link speeds can be lower.
