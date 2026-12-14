"""Reusable Poly Haven CC0 PBR material library for photoreal 3D architectural cutaway Shorts."""
import glob
import os
import bpy

PBR_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../tmp/pbr_assets"))


def _try(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except Exception:
        return None


def hex_rgba(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    return ((int(h[0:2], 16) / 255.0) ** 2.2, (int(h[2:4], 16) / 255.0) ** 2.2, (int(h[4:6], 16) / 255.0) ** 2.2, alpha)


def _find_tex(prefix, chan):
    matches = glob.glob(os.path.join(PBR_DIR, f"{prefix}_{chan}.*"))
    return matches[0] if matches else None


def make_pbr_mat(name, prefix=None, fallback_hex="#888888", scale=1.0, roughness=0.55, metallic=0.0, tint=None, coat=0.0, emission=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_rgba(fallback_hex)
        bsdf.inputs["Emission Strength"].default_value = emission

    diff_p = _find_tex(prefix, "diff") if prefix else None
    nor_p = _find_tex(prefix, "nor") if prefix else None
    rough_p = _find_tex(prefix, "rough") if prefix else None

    if diff_p or nor_p or rough_p:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale, scale, scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        if diff_p:
            t_d = nt.nodes.new("ShaderNodeTexImage")
            t_d.image = bpy.data.images.load(diff_p, check_existing=True)
            t_d.projection = "BOX"
            t_d.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], t_d.inputs["Vector"])
            if tint:
                mx = nt.nodes.new("ShaderNodeMix")
                mx.data_type = "RGBA"
                mx.blend_type = "MULTIPLY"
                mx.inputs[0].default_value = 0.42
                mx.inputs[7].default_value = hex_rgba(tint)
                nt.links.new(t_d.outputs["Color"], mx.inputs[6])
                nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
            else:
                nt.links.new(t_d.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = hex_rgba(fallback_hex)

        if rough_p:
            t_r = nt.nodes.new("ShaderNodeTexImage")
            t_r.image = bpy.data.images.load(rough_p, check_existing=True)
            t_r.image.colorspace_settings.name = "Non-Color"
            t_r.projection = "BOX"
            t_r.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], t_r.inputs["Vector"])
            nt.links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])

        if nor_p:
            t_n = nt.nodes.new("ShaderNodeTexImage")
            t_n.image = bpy.data.images.load(nor_p, check_existing=True)
            t_n.image.colorspace_settings.name = "Non-Color"
            t_n.projection = "BOX"
            t_n.projection_blend = 0.25
            nt.links.new(mp.outputs["Vector"], t_n.inputs["Vector"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = 0.8
            nt.links.new(t_n.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = hex_rgba(fallback_hex)
    return mat


def make_water_mat(name="Mat_Water", color_hex="#22D3EE", total_frames=1500, transmission=0.88):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba(color_hex)
    bsdf.inputs["Roughness"].default_value = 0.04
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    bsdf.inputs["IOR"].default_value = 1.333
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.45
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.14
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
    mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (6.5, 3.8, 2.2)
    mp.inputs["Location"].keyframe_insert("default_value", frame=total_frames)
    return mat


def make_glass_mat():
    mat = bpy.data.materials.new("Mat_Glass")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba("#E0F2FE")
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["Alpha"].default_value = 0.30
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.86
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 1.0
    return mat


def make_led_mat(ignite_start=1290, ignite_end=1360):
    mat = bpy.data.materials.new("Mat_LED")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_rgba("#38BDF8")
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = hex_rgba("#7DD3FC")
        bsdf.inputs["Emission Strength"].default_value = 0.0
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=1)
        bsdf.inputs["Emission Strength"].default_value = 0.0
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=ignite_start)
        bsdf.inputs["Emission Strength"].default_value = 16.0
        bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=ignite_end)
    return mat


def build_material_palette(total_frames=1500):
    return {
        "grass": make_pbr_mat("Grass", "grass", "#2E7D32", scale=0.65, roughness=0.78, tint="#4ADE80"),
        "soil": make_pbr_mat("Soil", "soil", "#5B3E29", scale=0.55, roughness=0.92),
        "clay": make_pbr_mat("Clay", "soil", "#4A2F1D", scale=0.45, roughness=0.95, tint="#7C4A2D"),
        "bedrock": make_pbr_mat("Bedrock", "concrete", "#334155", scale=0.45, roughness=0.90, tint="#475569"),
        "gravel": make_pbr_mat("Gravel", "concrete", "#64748B", scale=2.2, roughness=0.88, tint="#94A3B8"),
        "concrete": make_pbr_mat("Concrete", "concrete", "#CBD5E1", scale=0.6, roughness=0.50),
        "wood": make_pbr_mat("WoodDeck", "wood", "#9A6B42", scale=0.75, roughness=0.44, tint="#E6A972"),
        "fence": make_pbr_mat("WoodFence", "wood", "#7C5333", scale=0.85, roughness=0.62, tint="#C68B59"),
        "tile": make_pbr_mat("PoolTile", "tile", "#0E7490", scale=1.4, roughness=0.16, tint="#38BDF8", coat=0.75),
        "coping": make_pbr_mat("WhiteCoping", "concrete", "#F1F5F9", scale=0.8, roughness=0.35, tint="#FFFFFF"),
        "cushion": make_pbr_mat("LoungerWhite", None, "#F8FAFC", roughness=0.62),
        "foliage": make_pbr_mat("TreeLeaf", "grass", "#15803D", scale=1.2, roughness=0.75, tint="#22C55E"),
        "trunk": make_pbr_mat("TreeTrunk", "wood", "#5C3A21", scale=1.0, roughness=0.85, tint="#6B4423"),
        "steel": make_pbr_mat("RebarSteel", None, "#64748B", roughness=0.26, metallic=0.92),
        "pipe_orange": make_pbr_mat("PipeOrange", None, "#F97316", roughness=0.25, coat=0.5),
        "pipe_blue": make_pbr_mat("PipeBlue", None, "#0EA5E9", roughness=0.25, coat=0.5),
        "pump": make_pbr_mat("PumpBox", None, "#334155", roughness=0.35, metallic=0.6),
        "flow_glow": make_pbr_mat("FlowGlow", None, "#38BDF8", roughness=0.1, emission=12.0),
        "mud_water": make_water_mat("Mat_MudWater", "#785A3C", total_frames=total_frames, transmission=0.35),
        "water": make_water_mat("Mat_Water", "#22D3EE", total_frames=total_frames, transmission=0.88),
        "glass": make_glass_mat(),
        "led": make_led_mat(1290, 1365),
    }


def appliance_palette():
    """Glazed enamel, contrasting thermal cues and neutral trim for product sections."""
    specs = {
        'shell':('#BB3025',.24,.18,0), 'rim':('#BCC9D3',.26,.78,0),
        'iron':('#202C38',.35,.45,0), 'black':('#0B1521',.42,.1,0),
        'ink':('#101A22',.52,0,0), 'ivory':('#FFF1CC',.58,0,0),
        'white':('#FFFAEF',.32,0,.55), 'rice':('#FFF6DB',.68,0,0),
        'gold':('#EEA246',.29,.54,0),'copper':('#BC6531',.3,.55,0),
        'water':('#159ECD',.22,.1,.12),'foam':('#AAF5FF',.24,0,.4),
        'magnet':('#F44732',.29,.21,.18),'ferrite':('#1B7183',.33,.42,.2),
        'cook':('#FF701D',.28,0,2.2),'warm':('#4FFFC1',.3,0,1.45),
        'teal':('#1B5559',.36,.1,0),'tile':('#C6D7CE',.32,0,0),
    }
    return {k:make_pbr_mat('ap_'+k,None,color,roughness=rough,metallic=metal,
                           emission=emit,coat=.38 if k=='shell' else 0)
            for k,(color,rough,metal,emit) in specs.items()}
