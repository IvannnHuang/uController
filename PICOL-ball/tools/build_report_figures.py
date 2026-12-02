"""Build SVG report figures and editable Mermaid sources; no dependencies."""
from html import escape
from pathlib import Path

OUTPUT=Path(__file__).resolve().parents[1]/'docs/figures'


class Figure:
    def __init__(self,title,subtitle,height):
        self.parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="{height}" viewBox="0 0 1440 {height}" role="img" aria-labelledby="title desc">',
            '<title id="title">'+escape(title)+'</title><desc id="desc">'+escape(subtitle)+'</desc>',
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0 L10 5 L0 10 Z" fill="#276d62"/></marker><marker id="error-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0 0 L10 5 L0 10 Z" fill="#ad5439"/></marker></defs>',
            '<style>text{font-family:Arial,sans-serif;fill:#19353d}</style>',
            f'<rect width="1440" height="{height}" fill="#fff"/>']
        self.text(35,42,'PICOL-BALL / WEEKLY REPORT',14,'#087365',True)
        self.text(35,88,title,30,bold=True)
        self.text(35,121,subtitle,17,'#576c72')

    def text(self,x,y,text,size=16,color=None,bold=False,anchor='start'):
        color=f' style="fill:{color}"' if color else ''
        weight=' font-weight="bold"' if bold else ''
        self.parts.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}"{color}{weight}>'+escape(text)+'</text>')

    def box(self,x,y,width,height,title,lines,fill='#edf7f3',stroke='#b4d5c8',size=18):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="12" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        self.text(x+width/2,y+33,title,size,bold=True,anchor='middle')
        for i,line in enumerate(lines):self.text(x+width/2,y+65+24*i,line,16,anchor='middle')

    def arrow(self,points,label=None,error=False):
        data=' '.join(('M' if i==0 else 'L')+str(x)+' '+str(y) for i,(x,y) in enumerate(points))
        color='#ad5439' if error else '#276d62'
        marker='error-arrow' if error else 'arrow'
        self.parts.append(f'<path d="{data}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round" marker-end="url(#{marker})"/>')
        if label:self.text((points[0][0]+points[-1][0])/2,(points[0][1]+points[-1][1])/2-15,label,14,color,anchor='middle')

    def save(self,name,mermaid):
        self.parts.append('</svg>')
        (OUTPUT/(name+'.svg')).write_text('\n'.join(self.parts)+'\n',encoding='utf-8')
        (OUTPUT/(name+'.mmd')).write_text(mermaid.strip()+'\n',encoding='utf-8')


def main():
    OUTPUT.mkdir(exist_ok=True)
    f=Figure('System and data flow','Connected hardware, live orientation, and experimental displacement.',560)
    f.box(35,190,235,155,'MPU-6050',['Acceleration (g)','Angular rate (deg/s)','I2C address: 0x68'])
    f.box(360,190,245,155,'Pico 2 + MicroPython',['GP8 SDA / GP9 SCL','JSON stream ~50 Hz','GP15 calibration trigger'])
    f.box(700,190,290,155,'Python desktop',['Gyro bias + orientation','Experimental displacement','CSV recording'])
    f.box(1080,190,325,155,'3D paddle',['Solid model + orbit camera','Live rotation; estimated trail','Reset scene clears estimates'])
    f.arrow([(270,267),(360,267)],'I2C0')
    f.arrow([(605,267),(700,267)],'USB')
    f.arrow([(990,267),(1080,267)],'Pose / trail')
    f.box(360,400,245,85,'Push button',['Active low to GND'],fill='#edf2fb',stroke='#becde3')
    f.arrow([(482,400),(482,345)])
    f.text(505,380,'GP15',14,'#276d62')
    f.box(700,400,705,95,'Verified: live stream, rotation, Reset',['Experimental: displacement; drift is unresolved.'],fill='#fff5df',stroke='#ddc48a')
    f.save('system_flow','''flowchart LR
    IMU["MPU-6050<br/>Acceleration + angular rate"] -->|"I2C0: GP8 / GP9"| PICO["Pico 2 + MicroPython<br/>JSON ~50 Hz"]
    BUTTON["Push button<br/>GP15 to GND"] --> PICO
    PICO -->|USB| PY["Python desktop<br/>Orientation + experimental displacement<br/>CSV recording"]
    PY --> VIEW["3D paddle + trail<br/>Reset scene"]
    NOTE["Verified: rotation and Reset<br/>Displacement drift is unresolved"]
''')
    f=Figure('Why the position estimate drifts','Mechanism diagram. The numerical example is illustrative, not a sensor measurement.',590)
    f.box(35,185,220,150,'Raw acceleration',['Gravity + movement','Sensor-frame readings'])
    f.box(320,185,240,150,'Calibrate + rotate',['Convert to world frame','Subtract gravity'])
    f.box(625,185,190,150,'Residual a',['m/s^2','Small errors remain'])
    f.box(880,185,200,150,'Integrate once',['Estimated velocity','Errors accumulate'])
    f.box(1145,185,260,150,'Integrate again',['Estimated position','Drift can leave the view'])
    for a,b in ((255,320),(560,625),(815,880),(1080,1145)):f.arrow([(a,260),(b,260)])
    f.box(320,395,420,100,'Sources of residual error',['Bias, scale error, or incorrect tilt'],fill='#fff0e9',stroke='#d7ab97')
    f.arrow([(530,395),(530,365),(720,365),(720,335)],error=True)
    f.text(630,356,'Leaks into a',14,'#ad5439')
    f.box(830,385,575,130,'Illustrative constant-error example',['a_error = 0.02 m/s^2; elapsed time = 10 s','p_error = 0.5 x a_error x time^2 = 1.0 m'],fill='#fff5df',stroke='#ddc48a')
    f.text(35,555,'Reset clears velocity and position; it does not remove calibration or orientation error.',17,'#576c72')
    f.save('integration_drift','''flowchart LR
    RAW["Raw acceleration<br/>Gravity + movement"] --> WORLD["Calibrate and rotate<br/>Subtract gravity"]
    WORLD --> A["Residual acceleration"] --> V["Integrate: velocity"] --> P["Integrate: position"]
    ERROR["Bias / scale / tilt error"] -.-> A
    EXAMPLE["Illustration only<br/>0.02 m/s^2 constant residual<br/>1.0 m error after 10 s"]
    RESET["Reset clears estimates<br/>It does not correct the error source"]
''')
    f=Figure('Proposed measured-movement bench test','Planned protocol. No measured accuracy result is claimed.',600)
    f.box(35,190,265,150,'1 / Rest for 10 s',['Measure false displacement','Record calibration + axes'])
    f.box(380,190,280,150,'2 / Move 20 cm',['Sideways; then up / down','Stop at a measured endpoint'])
    f.box(740,190,280,150,'3 / Return to start',['Use a marked starting point','Repeat three trials'])
    f.box(1100,190,305,150,'4 / Compare errors',['Endpoint and closure error','Compare 1 s / 3 s / 10 s'])
    for a,b in ((300,380),(660,740),(1020,1100)):f.arrow([(a,265),(b,265)])
    f.box(35,410,1370,120,'Record for every run',['Raw samples, residual acceleration, velocity, displacement, and ruler distance.','Choose acceptable error before deciding whether the estimate is usable.'],fill='#edf2fb',stroke='#becde3')
    f.save('bench_test','''flowchart LR
    REST["Rest 10 s<br/>Measure false displacement"] --> MOVE["Move a measured 20 cm<br/>Sideways / upward / downward"]
    MOVE --> RETURN["Return to marked start<br/>Repeat three trials"]
    RETURN --> CHECK["Compare endpoint and closure error<br/>Compare 1 / 3 / 10 s windows"]
    NOTE["Planned test, not a completed benchmark<br/>Record raw samples and ruler distance"]
''')
    print('Built three SVG figures and three editable Mermaid sources in docs/figures.')


def export_browser_assets():
    """Export PNGs and the weekly PDF using an installed headless browser."""
    import os
    import shutil
    import subprocess
    import tempfile
    candidates=[shutil.which(name) for name in ("msedge","chrome","chromium","google-chrome")]
    candidates += [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                   r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                   r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    browser=next((str(path) for path in candidates if path and Path(path).is_file()),None)
    if browser is None:
        raise RuntimeError("PNG/PDF export needs an installed Edge or Chrome browser; SVGs are ready.")
    profile=Path(tempfile.gettempdir())/"picol-report-export-browser"
    flags=[browser,"--headless=new","--disable-gpu","--hide-scrollbars","--no-first-run",
           "--disable-background-networking","--user-data-dir="+str(profile)]
    options=dict(check=True,timeout=40,capture_output=True,text=True)
    if os.name=="nt":options["creationflags"]=subprocess.CREATE_NO_WINDOW
    for name,height in (("system_flow",560),("integration_drift",590),("bench_test",600)):
        subprocess.run(flags+["--window-size=1440,"+str(height),
                       "--screenshot="+str(OUTPUT/(name+".png")),(OUTPUT/(name+".svg")).as_uri()],**options)
        print("Exported "+name+".png")
    report=OUTPUT.parent/"weekly_report_2026-11-12.html"
    if report.exists():
        subprocess.run(flags+["--no-pdf-header-footer",
                       "--print-to-pdf="+str(report.with_suffix(".pdf")),report.as_uri()],**options)
        print("Exported "+report.with_suffix(".pdf").name)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",action="store_true",help="Also export PNGs and weekly PDF using Edge/Chrome")
    args=parser.parse_args()
    main()
    if args.export:export_browser_assets()
