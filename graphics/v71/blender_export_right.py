"""Draft sprite exporter. Blender 4.x, no paid services.
Only approved source GLBs, no game deployment. All views require review.
"""
import bpy, math, json, re, sys
from pathlib import Path
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

def bounds(obs):
    pts=[o.matrix_world @ Vector(v) for o in obs for v in o.bound_box]
    if not pts: raise ValueError("No mesh geometry")
    return Vector(tuple(min(p[i] for p in pts) for i in range(3))), Vector(tuple(max(p[i] for p in pts) for i in range(3)))

def mesh_objects():
    return [o for o in bpy.context.scene.objects if o.type=='MESH' and not o.hide_render]

def aim(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

def light(name,position,power,size,target):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size
    o=bpy.data.objects.new(name,d);bpy.context.collection.objects.link(o);o.location=position;aim(o,target)

def emission(name,value):
    m=bpy.data.materials.new(name);m.use_nodes=True
    nodes=m.node_tree.nodes;nodes.clear();e=nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=(value,value,value,1)
    out=nodes.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],out.inputs[0]);return m

def main(src,out,size):
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    meshes=mesh_objects();lo,hi=bounds(meshes);delta=hi-lo
    if max(delta.x,delta.y)<=0:raise ValueError('invalid bounds')
    # Standardize longitudinal axis to X, length 4.5 scene units; no guess about nose.
    theta=math.pi/2 if delta.y>delta.x else 0
    rot=Matrix.Rotation(theta,4,'Z');sc=4.5/max(delta.x,delta.y)
    xf=Matrix.Scale(sc,4) @ rot @ Matrix.Translation(-(lo+hi)/2)
    roots=[o for o in bpy.context.scene.objects if o.parent is None]
    for o in roots:o.matrix_world=xf @ o.matrix_world
    bpy.context.view_layer.update()
    lo,hi=bounds(meshes);center=(lo+hi)/2;length=hi.x-lo.x;height=hi.z-lo.z;width=hi.y-lo.y
    if length < 1.5*height or length < 1.25*width:raise ValueError(f'not a standard upright car: {tuple(hi-lo)}')
    s=bpy.context.scene
    s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=24;s.cycles.use_denoising=True
    s.render.resolution_x=size;s.render.resolution_y=size;s.render.resolution_percentage=100
    s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.render.image_settings.color_depth='8';s.render.image_settings.compression=25
    s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.7,.76,.85,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.55
    s.view_settings.view_transform='AgX'
    cd=bpy.data.cameras.new('Orthographic');cam=bpy.data.objects.new('Orthographic',cd);bpy.context.collection.objects.link(cam);s.camera=cam;cd.type='ORTHO';cd.ortho_scale=length*1.12;cd.clip_end=100
    # Symmetric lights, identical for both candidate side views.
    light('Top',(0,0,5),1100,5,center)
    light('Left',(-2,-4,3),900,4,center);light('Right',(2,4,3),900,4,center)
    light('Fill A',(3,-3,1.8),350,3,center);light('Fill B',(-3,3,1.8),350,3,center)
    wheel_re=re.compile(r'wheel|tire|tyre|rim|pneu|jante',re.I)
    wheels=[]
    for o in meshes:
        a,b=bounds([o]);d=b-a;c=(a+b)/2
        names=' '.join([o.name,o.data.name]+[sl.material.name for sl in o.material_slots if sl.material])
        if wheel_re.search(names) and d.x<length*.28 and d.z<height*.8 and c.z<lo.z+height*.48 and abs(c.x-center.x)>length*.15:
            wheels.append((o,c,d))
    # Decide nose from explicit front/rear labels on wheels, never from body shape alone.
    front_x=[];rear_x=[]
    for o,c,d in wheels:
        name=(o.name+" "+o.data.name).lower()
        front=bool(re.search(r'front|avant',name));rear=bool(re.search(r'rear|back|arriere',name))
        if front and not rear:front_x.append(c.x)
        if rear and not front:rear_x.append(c.x)
    nose=None
    if front_x and rear_x:
        f=sum(front_x)/len(front_x);r=sum(rear_x)/len(rear_x)
        if abs(f-r)>length*.35 and all(abs(x-f)<length*.10 for x in front_x) and all(abs(x-r)<length*.10 for x in rear_x):
            nose=1 if f>r else -1
    print("Explicit wheel labels, nose axis:",nose)
    def render(path):
        s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    manifest={'source':str(src.name),'resolution':[size,size],'status':'draft_needs_visual_review','views':{},'mesh_count':len(meshes),'wheel_candidates':[o.name for o,c,d in wheels]}
    # Camera from -Y projects +X to the right. Only label right-facing when supported by named geometry.
    manifest['nose_axis']=nose
    manifest['rights_status']='draft_only'
    views=[('right_candidate',-nose)] if nose is not None else [('A',-1),('B',1)]
    for view,sign in views:
        folder=out/view;folder.mkdir(exist_ok=True)
        cam.location=center+Vector((0,sign*10,0));aim(cam,center);bpy.context.view_layer.update()
        for o in meshes:o.hide_render=False
        render(folder/'full.png')
        visible=[(o,c,d) for o,c,d in wheels if (c.y-center.y)*sign>width*.10]
        groups=[[o for o,c,d in visible if (c.x-center.x)*(-sign)<0],[o for o,c,d in visible if (c.x-center.x)*(-sign)>0]]
        item={'orientation':'right_candidate_needs_visual_review' if nose is not None else 'unverified','wheel_layers':False,'masks':{}}
        if all(groups) and len(wheels)>1:
            for o,c,d in wheels:o.hide_render=True
            render(folder/'body.png')
            anchors=[]
            for name,group in zip(('wheel_rear','wheel_front') if nose is not None else ('wheel_left','wheel_right'),groups):
                for o in meshes:o.hide_render=o not in group
                render(folder/(name+'.png'))
                a,b=bounds(group);uv=world_to_camera_view(s,cam,(a+b)/2)
                anchors.append({'layer':name,'x':round(uv.x*size,2),'y':round((1-uv.y)*size,2),'radius':round((b.z-a.z)/2/cd.ortho_scale*size,2)})
            item['wheel_layers']=True;item['anchors']=anchors
        # Named material masks, never pretend a missing mask is complete.
        black=emission('Mask black',0);white=emission('Mask white',1)
        for label,pat in [('paint',r'paint|car.?body|body.?color|bodywork|carrosserie'),('glass',r'glass|window|windscreen|windshield|vitre')]:
            changes=[];hits=[]
            for o in meshes:
                o.hide_render=any(o==w[0] for w in wheels) if item['wheel_layers'] else False
                for sl in o.material_slots:
                    old=sl.material
                    if old:
                        hit=bool(re.search(pat,old.name,re.I));changes.append((sl,sl.link,old,hit))
                        if hit:hits.append(old.name)
            if hits:
                for sl,link,old,hit in changes:sl.link='OBJECT';sl.material=white if hit else black
                old_transform=s.view_settings.view_transform;s.view_settings.view_transform='Standard'
                render(folder/(label+'_mask_draft.png'))
                s.view_settings.view_transform=old_transform
                for sl,link,old,hit in changes:sl.material=old;sl.link=link
            item['masks'][label]=sorted(set(hits))
        for o in meshes:o.hide_render=False
        manifest['views'][view]=item
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'studio.blend'))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:];main(Path(args[0]).resolve(),Path(args[1]).resolve(),int(args[2]) if len(args)>2 else 2048)
