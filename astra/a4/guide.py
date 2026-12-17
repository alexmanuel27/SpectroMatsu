"""Generate the A4 placement, inner layer and fit guide with ReportLab."""
import re
from pathlib import Path
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas
from audit import REAR_DIGITAL
from layout import blocks, ground_ties, name, numbers, pads

root = Path(__file__).resolve().parent
pcb = (root/'astra.kicad_pcb').read_text()
pin = dict(pads(pcb))
pdf = Canvas(str(root/'review/assembly.pdf'), pagesize=(297*mm, 210*mm))
pdf.setTitle('Astra A4  /  Assembly and alignment')
ink, teal, blue, amber = '#102D40', '#057669', '#31649B', '#BA4C1A'
pale, white, grey = '#ECF4F6', '#FFFFFF', '#587184'


def label(x, y, s, pt=9, color=ink, bold=False, mid=False, angle=0):
    pdf.saveState()
    pdf.translate(x*mm, (210-y)*mm)
    pdf.rotate(angle)
    pdf.setFillColor(HexColor(color))
    pdf.setFont('Helvetica-Bold' if bold else 'Helvetica', pt)
    (pdf.drawCentredString if mid else pdf.drawString)(0, -pt*.34, s)
    pdf.restoreState()


def box(x, y, w, h, color, r=.6):
    pdf.setFillColor(HexColor(color))
    pdf.roundRect((x-w/2)*mm, (210-y-h/2)*mm, w*mm, h*mm, r*mm, stroke=0, fill=1)


def dot(x, y, r, color):
    pdf.setFillColor(HexColor(color))
    pdf.circle(x*mm, (210-y)*mm, r*mm, stroke=0, fill=1)


def polygon(pts, col):
    path = pdf.beginPath()
    for i, (x, y) in enumerate(pts):
        (path.lineTo if i else path.moveTo)(x*mm, (210-y)*mm)
    path.close()
    pdf.setFillColor(HexColor(col))
    pdf.drawPath(path, stroke=0, fill=1, fillMode=0)


def panel(x, y, scale, rear=False, mode='map'):
    def xy(a,b):
        return x+((30-a) if rear else a)*scale, y+b*scale

    outline = [(1,0),(29,0),(30,1),(30,34),(29,35),(1,35),(0,34),(0,1)]
    polygon([xy(*p) for p in outline], pale if mode != 'fit' else ink)
    if mode == 'fit':
        polygon([xy(.1+.99333*a,.1+.99429*b) for a,b in outline], white)
    if mode.startswith('In'):
        for z in blocks(pcb,'zone'):
            if name(z,'layer') != mode:
                continue
            segment = z.split('(filled_polygon')[1]
            coords = re.findall(r'\(xy ([\d.]+) ([\d.]+)\)', segment)
            pts = [xy(float(a)-100, float(b)-80) for a,b in coords]
            polygon(pts, {'AV5':blue, 'VSW':amber, 'GND':teal}[name(z,'net')])
        for via in blocks(pcb, 'via'):
            a,b = numbers(via,'at')
            dot(*xy(a-100,b-80), .15*scale, white)
    for yy in (2.4,32.6):
        dot(*xy(2.4,yy),1.1*scale,ink)
        dot(*xy(2.4,yy),1.1*scale-.16,white)
    if rear and mode == 'map':
        for a,b,w,h,col in [(15,7.2,20.12,12.5,'#CADCE6'),(14.84,24.75,18.3,20,ink),
                            (27.35,25.60,3.8,7.5,teal)]:
            box(*xy(a,b),w*scale,h*scale,col,1.3)
        label(*xy(15,6.6),'J1    /    14 positions',12,ink,True,True)
        label(*xy(15,8.05),'Head index at lower left',9,ink,False,True)
        label(*xy(15,14.18),'Disconnect USB before swapping heads',9,amber,True,True)
        label(*xy(14.84,23.5),'A1   /   XIAO SAMD21',11,white,True,True)
        label(*xy(14.84,26.35),'Fit two straight 7-pin rows',9,white,False,True)
        label(*xy(14.84,33.3),'USB',10,white,True,True)
        for a,b,s in [(27.05,20.45,'J2'),(27.05,21.5,'K   1'),(27.05,30.5,'A+  2'),
                      (19.9,32.37,'5 V'),(9.7,32.37,'D0'),(19.9,24.75,'D10')]:
            label(*xy(a,b),s,8,white if a<24 else ink,True,True)
    for fp in blocks(pcb,'footprint'):
        ref = name(fp,'property "Reference"')
        if ref in ('A1','J1','J2'):
            for pad in re.findall(r'\n\t\t\(pad .*?\n\t\t\)', fp,re.S):
                n = name(pad,'pad')
                a,b = pin[ref+'.'+n][1]
                pos = xy(a-100,b-80)
                radius = numbers(pad,'drill')[0]*scale/2
                col = amber if n=='1' else grey
                if mode == 'map':
                    dot(*pos,scale*.72,col)
                    if rear and ref == 'J1':
                        label(*pos,n,8,white,True,True)
                        head = ['+5','G','-','-','+5','CLK','G','ST','TRG','NC','-','-','EOS','VID'][int(n)-1]
                        label(*xy(a-100,b-80+(1.2 if int(n)<=7 else -1.2)),head,7,ink,True,True)
                    else:
                        dot(*pos,radius,white)
                else:
                    if mode == 'fit':
                        dot(*pos,radius+.09,col)
                    dot(*pos,radius,white)
            continue
        if mode != 'map' or rear:
            continue
        a,b,*rot = numbers(fp,'at')
        vertical = bool(rot and rot[0]%180)
        a,b = a-100,b-80
        if ref in ('J3','L1'): a,b = (2.97,18.3) if ref=='J3' else (19.25,32)
        w,h = {'U1':(3.3,2.7),'U2':(3.3,2.7),'U3':(5.9,8.8),'U4':(3.5,2.1),
               'U5':(2.1,1.75),'U6':(2.35,1.95),'U7':(3.3,2.7),'U8':(3.3,2.7),
               'U9':(5.6,4.7),'J3':(6.6,5.25),'D1':(4.05,1.7),'D2':(4.05,1.7),'L1':(4.1,4.1)
              }.get(ref, (3,1.48) if ref in ('C11','C12','C13','C15','C16','L2') else (2.58,1.22))
        if vertical: w,h=h,w
        col = {'U':ink,'J':teal,'R':blue,'C':teal}.get(ref[0],amber)
        box(*xy(a,b),w*scale,h*scale,col)
        label(*xy(a,b),ref,7.5 if ref[0] in 'RC' else 9,white,True,True,90 if vertical else 0)
        if ref[0] in 'UJD':
            px,py = pin[ref+'.1'][1]
            dot(*xy(px-100,py-80),.85,'#FFCF67')


def page(title, number):
    label(14,10,'SPECTROMATSU     /     ASTRA A4                                      30 × 35 mm     /     FOUR LAYERS',9,teal,True)
    label(270,10,f'0{number}  /  03',9,grey,True)
    label(14,21,title,20,ink,True)


page('Assembly and polarity',1)
for x,side in [(14,False),(161,True)]:
    label(x,32,'Rear    /    USB down' if side else 'Front    /    53 SMT placements',12,ink,True)
    panel(x,39,4,side)
label(14,187,'Yellow marks pin 1. D1 cathode left, D2 cathode right. J3 opens to the left.',9)
label(14,193,'Match the pin-1 dots to the placement preview before approving assembly.',9)
label(161,187,'J2 uses JST EH at 2.50 mm. Pin 1 is the cathode. Pin 2 is the anode.',9)
label(161,193,'J1 labels show socket numbers. NC holds head pin 8. Dashes mark empty holes.',9)
label(14,203,'Reference map   /   Nominal 4× scale   /   Colored blocks identify parts and do not define courtyards.',8,grey)
pdf.showPage()
page('Inner copper and mechanical checks',2)
for x,layer in [(14,'In1.Cu'),(112,'In2.Cu')]:
    label(x,33,layer + ('    /    Ground return' if x==14 else '    /    Ground and power'),12,ink,True)
    panel(x,40,2.9,False,layer)
label(14,150,'Green    /    GND',10,teal,True)
label(112,150,'Green    /    GND',10,teal,True)
label(155,150,'Blue    /    AV5',10,blue,True)
label(112,157,'Orange    /    VSW',10,amber,True)
for i,s in enumerate(['Both layers are shown from the front. White circles show drill locations.',
                      'In1 is the common ground return for the head, converter and logic.',
                      'In2 places ground under rear digital tracks. AV5 and VSW occupy separate areas.',
                      'R18 feeds the ADC. R21 feeds the clock buffer. Both filters stay on front copper.']):
    label(14,169+6*i,s,10)
label(215,33,'Fit template    /    1:1',12,ink,True)
panel(231,43,1,True,'fit')
label(215,86,'Rear view, USB down. Print at 100%.',9,ink,True)
box(240,95,50,.24,ink,0)
for x in (215,265): box(x,95,.24,2.5,ink,0)
label(240,100,'50 mm scale check',9,grey,False,True)
for i,s in enumerate(['Check both 7.62 mm socket rows,',
                      'the 2.54 mm spacing along each row',
                      'and the notch at the left of J1.',
                      '', 'The socket center is 15.0 mm from',
                      'the left and 7.2 mm from the top.',
                      'Use the head drawing for slit offset.',
                      '', 'Before inserting a head, measure',
                      '4.75 to 5.25 V at J1 pads 1 and 5,',
                      'referenced to pad 2. Verify pad 7',
                      'is grounded and pad 10 is isolated.']):
    label(215,113+i*5.7,s,9)
label(14,203,'Prototype   /   Verify insertion depth and optical alignment with real parts before building the enclosure.',8,grey)
pdf.showPage()
page('Rear digital traces and ground stitching',3)
label(14,31,'In2.Cu with rear signals projected from the front',11,ink,True)
scale, x0, y0 = 4.55, 14, 37
panel(x0,y0,scale,False,'In2.Cu')
gold, mint = '#FFE184', '#91EAD7'


def project(p):
    a,b = p
    return x0+(a-100)*scale, y0+(b-80)*scale


def line(a,b,width,col):
    pdf.setStrokeColor(HexColor(col))
    pdf.setLineWidth(width*mm)
    pdf.setLineCap(1)
    pdf.line(a[0]*mm,(210-a[1])*mm,b[0]*mm,(210-b[1])*mm)


def marker(x,y,dedicated):
    dot(x,y,1.98 if dedicated else 1.38,ink)
    dot(x,y,1.57 if dedicated else 1.04,gold if dedicated else mint)
    dot(x,y,.70 if dedicated else .52,ink)


tracks = [s for s in blocks(pcb,'segment')
          if name(s,'layer')=='B.Cu' and name(s,'net') in REAR_DIGITAL]
for width,col in [(1.52,ink),(.83,gold)]:
    for s in tracks:
        line(project(numbers(s,'start')),project(numbers(s,'end')),width,col)
ties, dedicated = ground_ties(pcb)
for p in sorted(ties):
    marker(*project(p),p in dedicated)

label(164,34,'Reading the overlay',13,ink,True)
for i,(color,txt) in enumerate([(teal,'GND connected to In1'), (blue,'AV5 from the 5 V regulator'),
                                (amber,'VSW from the USB load switch')]):
    yy=44+i*8
    box(168,yy,8,4,color)
    label(177,yy,txt,10)
line((164,68),(172,68),1.52,ink)
line((164,68),(172,68),.83,gold)
label(177,68,f'{len(REAR_DIGITAL)} digital nets on the rear layer',10)
for y,flag,txt in [(76,True,f'{len(dedicated)} dedicated stitching vias'),
                   (84,False,f'{len(ties-dedicated)} component vias that also join the grounds')]:
    marker(168,y,flag)
    label(177,y,txt,10)
label(164,99,'Where the current returns',13,ink,True)
for i,s in enumerate([
    'The front analog path runs over the continuous In1 ground.',
    'The rear digital traces follow the green area on In2. At a',
    'signal layer change, a nearby ground via lets the return',
    'current change layers too. Both outer layers are free of fills.',
    '',
    'The blue feed passes between A1 pins 3 and 4 and runs',
    'along the left and top edges to supply the sensor and ADC.',
    'The orange area supplies the boost converter and lamp.',
]):
    label(164,109+i*5.7,s,10)
box(223,176,119,30,pale,2)
label(168,168,'Layout check',10,teal,True)
label(168,176,'Each digital endpoint is within 2.6 mm of a ground via',10)
label(168,182,'that joins both layers. Verify noise on the assembled board.',10)
label(14,203,'Overlay excludes V33, BOOST sense and LDO_IN. White holes show drill locations. See routing.txt for measured distances.',8,grey)
pdf.save()
