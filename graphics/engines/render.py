"""Turbo Legends: procedural engine geometry candidates, NOT OEM CAD.
Run: blender -b -t 4 --python graphics/engines/render.py -- --mode pilot
"""
import bpy, math, sys, json, hashlib, argparse, re
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
P=Path(__file__).parent
def catalogue():
    data=json.loads((P/'catalogue.json').read_text())
    out={}
    for car in data['voitures']:
        for e in [car['origine']]+car['swaps']:
            k=tuple(e[f] for f in ('designation','architecture_catalogue','cylindree_l_catalogue','aspiration_catalogue','carburant'))
            out.setdefault(k,[]).append({'car':car['id'],'swap':e['cle']})
    assert len(out)==238
    return list(out.items())
def mat(name,c,metal=0.7,rough=0.35):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    return m
def finish(o,n,m,bevel=0):
    o.name=n;o.data.materials.append(m)
    if bevel:
        v=o.modifiers.new('Machined edges','BEVEL');v.width=bevel;v.segments=2
        w=o.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return o
def cube(n,p,d,m,b=.035,angle=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.rotation_euler.x=angle
    return finish(o,n,m,b)
def cyl(n,p,r,h,m,axis=(0,0,1),verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=h,location=p)
    o=bpy.context.object;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return finish(o,n,m,.012)
def ring(n,p,r,th,m,axis=(0,0,1)):
    bpy.ops.mesh.primitive_torus_add(major_segments=40,minor_segments=12,location=p,major_radius=r,minor_radius=th)
    o=bpy.context.object;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return finish(o,n,m)
def rod(n,a,b,r,m):
    a,b=Vector(a),Vector(b);return cyl(n,(a+b)/2,r,(b-a).length,m,b-a,24)
def pipe(n,pts,r,m):
    c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.resolution_u=12;c.bevel_depth=r;c.bevel_resolution=3
    s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for bp,p in zip(s.bezier_points,pts):
        bp.co=p;bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
    o=bpy.data.objects.new(n,c);bpy.context.collection.objects.link(o);c.materials.append(m)
def label(n,p,size,m,angle=0):
    bpy.ops.object.text_add(location=p);o=bpy.context.object;o.data.body=n;o.data.size=size
    o.data.align_x='CENTER';o.rotation_euler.x=angle;o.data.materials.append(m)
def render(k,links,out,res,samples,save_blend):
    ref,arch,litres,asp,fuel=k
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    for m in list(bpy.data.materials):
        if m.users==0:bpy.data.materials.remove(m)
    steel=mat('Brushed steel',(.37,.40,.44),.88,.27);alu=mat('Cast aluminium',(.42,.43,.45),.78,.41)
    iron=mat('Cast iron',(.095,.105,.12),.65,.43);black=mat('Coated cover',(.025,.03,.037),.28,.32)
    gold=mat('Brass',(.55,.32,.09),.8,.29);copper=mat('Exhaust alloy',(.38,.22,.13),.82,.33)
    rubber=mat('Rubber',(.018,.021,.024),.02,.58);white=mat('Engraving',(.65,.68,.72),.2,.37)
    rotary=arch in ('R2','rotatif 2 rotors')
    n=2 if rotary else int(re.search(r'\d+',arch).group())
    b=1 if arch.startswith('I') or rotary else 4 if arch=='W16' else 2
    angles=[0] if b==1 else [-90,90] if arch.startswith('B') else [-7.5,7.5] if arch=='VR6' else [-52,-20,20,52] if b==4 else [-45,45]
    per=n//b
    pitch=max(.62,min(1.05,(litres/n/.43)**(1/3)*.84))
    bore=pitch*.36;length=pitch*per+.32
    if rotary:
        for i in range(2):
            x=(i-.5)*1.12
            cyl('Rotor housing',(x,0,1.3),.82,.57,alu,(1,0,0))
            cyl('Rotor triangular section',(x,0,2.52),.60,.35,steel,(1,0,0),3)
            for a in range(3):
                cyl('Apex detail',(x,.51*cos(a*2*pi/3),2.52+.51*sin(a*2*pi/3)),.06,.40,gold,(1,0,0))
        cyl('Eccentric shaft',(0,0,.60),.13,3,steel,(1,0,0))
        cube('Lower housing',(0,0,.25),(2.6,1.45,.34),iron)
    else:
        cyl('Crankshaft main axis',(0,0,.66),.14,length+.48,steel,(1,0,0))
        for i in range(per):
            x=(i-(per-1)/2)*pitch
            a=i*2*pi/max(3,per);y=.15*cos(a);z=.66+.15*sin(a)
            cyl('Crank journal',(x,y,z),.13,pitch*.44,steel,(1,0,0))
            for q in (-.29,.29):
                cyl('Counterweight',(x+q*pitch,0,.66),.31,.10,iron,(1,0,0))
        cube('Sump',(0,0,.18),(length+.15,.93,.32),black)
        for bank,deg in enumerate(angles):
            a=math.radians(deg);normal=(0,-sin(a),cos(a));offset=(bank-(b-1)/2)*(.16 if b>1 else 0)
            def p(x,y,z):
                return (x+offset,y*cos(a)-z*sin(a),.92+y*sin(a)+z*cos(a))
            block_z=.59;block_h=.70
            # Open cylinder liners, with side rails and end walls. Approximate, not measured OEM geometry.
            for j in range(per):
                x=(j-(per-1)/2)*pitch
                for z in (.30,.88):
                    ring('Cylinder liner rim',p(x,0,z),bore,.045,steel,normal)
                for i in range(12):
                    t=i*2*pi/12
                    cyl('Liner casting',p(x+bore*cos(t),bore*sin(t),block_z),.10,block_h,iron,normal,16)
                cyl('Piston '+str(bank*per+j+1),p(x,0,1.43),bore*.90,.31,alu,normal)
                for z in (1.34,1.44,1.51):
                    ring('Piston ring',p(x,0,z),bore*.9,.014,steel,normal)
                rod('Connecting rod',p(x,0,.99),p(x,0,1.26),.072,steel)
                ring('Big end',p(x,0,1.00),.11,.037,steel,(1,0,0))
                # Head deck details, ports and injector/plug
                cyl('Injector' if fuel=='diesel' else 'Spark plug',p(x,0,2.00),.046,.28,steel,normal,24)
                for yy in (-.29,.29):
                    cyl('Head fastener',p(x,yy,1.88),.045,.10,steel,normal,6)
                cyl('Intake port',p(x,.52,1.92),.15,.24,alu,(0,cos(a),sin(a)))
                pipe('Exhaust runner',[p(x,-.51,1.92),p(x,-.84,1.85),p(x,-1.02,1.48),p(length/2,-1.14,1.21)],.076,copper)
                if ref=='S54B32':
                    cyl('Individual throttle body',p(x,.89,1.94),.17,.30,alu,(0,cos(a),sin(a)))
                    cyl('Throttle butterfly',p(x,1.05,1.94),.125,.025,gold,(0,cos(a),sin(a)))
                    ring('Throttle bellmouth',p(x,1.08,1.94),.14,.025,steel,(0,cos(a),sin(a)))
                else:
                    pipe('Intake runner',[p(x,.56,1.94),p(x,.80,2.05),p(x,.93,2.19)],.105,alu)
            for side in (-1,1):
                cube('Block side rail',p(0,side*(bore+.11),block_z),(length,.20,block_h),iron,.035,a)
                for j in range(per*2):
                    x=(j-(per*2-1)/2)*pitch/2
                    cube('Casting rib',p(x,side*(bore+.23),block_z),(.065,.13,.61),alu,.012,a)
            for x in (-length/2,length/2):
                cube('Block end plate',p(x,0,block_z),(.16,bore*2+.48,block_h),iron,.035,a)
            cube('Head casting',p(0,0,1.86),(length+.10,bore*2+.40,.28),alu,.04,a)
            cams=1 if re.search(r'8V|D7F|M10B18|TU1|TU3|TU9|RB20E',ref,re.I) else 2
            pushrod=bool(re.search(r'LS[1367]|LT1|HEMI|Small Block|Windsor|Viper|8.0 V10|454|250 L6',ref,re.I))
            if not pushrod:
                for yy in ([0] if cams==1 else [-.21,.21]):
                    cyl('Camshaft',p(0,yy,2.26),.065,length,(steel),(1,0,0))
                    for j in range(per):
                        x=(j-(per-1)/2)*pitch
                        for q in (-.11,.11):
                            cyl('Cam lobe',p(x+q,yy,2.30),.12,.09,steel,(1,0,0))
            else:
                for j in range(per):
                    x=(j-(per-1)/2)*pitch
                    for yy in (-.15,.15):rod('Rocker arm',p(x,yy,2.15),p(x+.13,yy,2.25),.055,steel)
            cover=cube('Valve cover',p(0,0,2.80),(length+.11,bore*2+.36,.26),black,.08,a)
            for yy in (-.24,0,.24):
                cube('Cover rib',p(0,yy,2.96),(length-.09,.06,.045),alu,.012,a)
            if ref=='S54B32':label('M POWER',p(0,-.17,2.994),.22,white,a)
            if ref!='S54B32':
                cube('Intake plenum',p(0,1.02,2.25),(length,.33,.31),black,.07,a)
            for yy in (-.18,.18):
                cyl('Timing sprocket',p(-length/2-.16,yy,2.23),.19,.10,steel,(1,0,0))
    asp_text=(asp+' '+ref).lower()
    turbos=4 if 'quadriturbo' in asp_text else 2 if any(s in asp_text for s in ('biturbo','dett','2jz-gte','13b-rew')) else 1 if asp=='turbo' else 0
    if ref=='1JZ-GTE VVT-i':turbos=1
    for i in range(turbos):
        x=(i-(turbos-1)/2)*.80;y=1.85 if b==1 else (1 if i%2==0 else -1)*2.65
        z=1.12
        ring('Turbo compressor housing',(x,y,z),.31,.13,alu,(1,0,0))
        ring('Turbo turbine housing',(x+.31,y,z),.27,.12,iron,(1,0,0))
        cyl('Compressor inlet',(x-.15,y,z),.19,.20,steel,(1,0,0))
        for j in range(9):
            t=j*2*pi/9;rod('Compressor blade',(x-.27,y,z),(x-.27,y+.15*cos(t),z+.15*sin(t)),.016,alu)
        pipe('Boost pipe',[(x,y,z+.25),(x,y,z+.69),(x,y*.62,z+.89)],.11,alu)
    if asp=='compresseur':
        cube('Supercharger',(0,0,3.55),(1.2,.78,.50),alu,.09)
        cyl('Drive pulley',(-.74,0,3.55),.26,.15,steel,(1,0,0))
    # Frame the actual geometry, not a hardcoded engine size.
    bpy.context.view_layer.update()
    bounds=[Vector(o.matrix_world @ Vector(v)) for o in bpy.context.scene.objects if o.type in ('MESH','CURVE','FONT') for v in o.bound_box]
    lo=Vector(tuple(min(v[i] for v in bounds) for i in range(3)));hi=Vector(tuple(max(v[i] for v in bounds) for i in range(3)))
    center=(lo+hi)/2
    floor=mat('Dark epoxy',(.027,.032,.045),.28,.29)
    cube('Studio floor',(0,0,-.08),(200,200,.12),floor,0)
    bpy.ops.object.camera_add(location=center+Vector((7,-10,6.0)))
    cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    rot=cam.rotation_euler.to_matrix().transposed()
    projections=[rot@(v-center) for v in bounds]
    w=max(v.x for v in projections)-min(v.x for v in projections)
    h=max(v.y for v in projections)-min(v.y for v in projections)
    cam.data.ortho_scale=max(w,h*1.5)*1.19
    scene=bpy.context.scene;scene.camera=cam
    def light(n,xyz,energy,color,size):
        bpy.ops.object.light_add(type='AREA',location=xyz);o=bpy.context.object;o.name=n;o.data.energy=energy;o.data.color=color;o.data.shape='DISK';o.data.size=size;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    light('Softbox key',(1,-4,7),1700,(.82,.9,1),5)
    light('Warm rim',(-5,3,5),2000,(1,.24,.15),4)
    light('Cyan rim',(5,4,4),1800,(.12,.62,1),4)
    light('Fill',(-4,-2,3),900,(.9,.95,1),3)
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.025,.035,.055,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.35
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=max(samples,64);scene.cycles.use_denoising=False
    scene.render.resolution_x=res;scene.render.resolution_y=int(res/1.5);scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    ident=re.sub(r'[^a-zA-Z0-9]+','-',ref).strip('-')+'-'+hashlib.sha256(json.dumps(k,ensure_ascii=False).encode()).hexdigest()[:10]
    scene.render.filepath=str((out/(ident+'.png')).resolve())
    if not rotary:
        assert sum(o.name.startswith('Piston ') and not o.name.startswith('Piston ring') for o in bpy.context.scene.objects)==n
    assert sum(o.name.startswith('Turbo compressor housing') for o in bpy.context.scene.objects)==turbos
    if save_blend:bpy.ops.wm.save_as_mainfile(filepath=str((out/(ident+'.blend')).resolve()))
    bpy.ops.render.render(write_still=True)
    (out/(ident+'.json')).write_text(json.dumps({'key':k,'links':links,'image':ident+'.png','cylinders':0 if rotary else n,'rotors':2 if rotary else 0,'turbos':turbos,'status':'candidate_visual_review_required','geometry':'procedural approximation, not OEM-specific CAD'},ensure_ascii=False,indent=2))
    print('RENDERED',ref,ident,flush=True)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['pilot','batch'],default='pilot')
    parser.add_argument('--shard',type=int,default=0);parser.add_argument('--shards',type=int,default=12)
    parser.add_argument('--resolution',type=int,default=1536);parser.add_argument('--samples',type=int,default=24)
    parser.add_argument('--out',default='engine_output')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    records=catalogue()
    if args.mode=='pilot':records=[(k,v) for k,v in records if k[0] in ('ARY','S54B32','13B-REW','LS3')]
    else:records=[(k,v) for i,(k,v) in enumerate(records) if i%args.shards==args.shard]
    assert records
    for k,v in records:render(k,v,out,args.resolution,args.samples,args.mode=='pilot')
if __name__=='__main__':main()
