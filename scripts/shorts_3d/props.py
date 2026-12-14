"""Articulated 3D hero props for Zack D. Films MITM explainer: desks, hinged lockbox, snapping padlocks, heart note, laptop."""
import math
import bpy
from studio import _try, kf_loc_rot, make_mat


def _bevel_box(name, size, loc, mat, parent=None, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = bevel
    mod.segments = 3
    _try(bpy.ops.object.shade_smooth)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    obj.location = loc
    return obj


def build_desk(name, loc=(0, 0, 0)):
    root = bpy.data.objects.new(f"Desk_{name}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    m_wood = make_mat("WoodDesk", "#D9B382", roughness=0.52)
    m_metal = make_mat("DeskLeg", "#64748B", roughness=0.4, metallic=0.6)
    _bevel_box(f"{name}_Top", (0.95, 0.55, 0.045), (0, 0, 0.74), m_wood, root, 0.012)
    for lx in (-0.42, 0.42):
        for ly in (-0.22, 0.22):
            _bevel_box(f"{name}_Leg_{lx}_{ly}", (0.04, 0.04, 0.74), (lx, ly, 0.37), m_metal, root, 0.005)
    return root


def build_heart_note(name="HeartNote", loc=(0, 0, 0.8)):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    m_paper = make_mat("NotePink", "#FBCFE8", roughness=0.75)
    m_heart = make_mat("HeartRed", "#E11D48", roughness=0.35)
    _bevel_box("NoteLeft", (0.14, 0.11, 0.006), (-0.07, 0, 0), m_paper, root, 0.002)
    flap = bpy.data.objects.new("NoteFlapPivot", None)
    bpy.context.scene.collection.objects.link(flap)
    flap.parent = root
    flap.location = (0, 0, 0.004)
    _bevel_box("NoteRight", (0.14, 0.11, 0.006), (0.07, 0, 0), m_paper, flap, 0.002)
    _bevel_box("HeartIcon", (0.036, 0.036, 0.008), (0.0, 0.0, 0.006), m_heart, root, 0.006)
    return {"root": root, "flap": flap}


def build_lockbox(name="LockBox", brand_tag="SAMLENG 3D", loc=(0, 0, 0.8)):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    m_steel = make_mat("BrushedSteel", "#CBD5E1", roughness=0.28, metallic=0.82, coat=0.25)
    m_inner = make_mat("SteelDark", "#475569", roughness=0.45, metallic=0.75)
    m_text = make_mat("BrandEmboss", "#334155", roughness=0.3, metallic=0.6)

    # Box base + dark interior cavity
    _bevel_box("BoxBase", (0.34, 0.24, 0.14), (0, 0, 0.07), m_steel, root, 0.015)
    _bevel_box("BoxCavity", (0.30, 0.20, 0.02), (0, 0, 0.135), m_inner, root, 0.004)
    # Front clasp bracket for padlocks
    _bevel_box("BoxClasp", (0.08, 0.025, 0.05), (0, -0.125, 0.11), m_inner, root, 0.004)

    # Hinged Lid Pivot at back edge (+y)
    lid_piv = bpy.data.objects.new("BoxLidPivot", None)
    bpy.context.scene.collection.objects.link(lid_piv)
    lid_piv.parent = root
    lid_piv.location = (0, 0.12, 0.14)
    _bevel_box("BoxLid", (0.35, 0.25, 0.038), (0, -0.12, 0.019), m_steel, lid_piv, 0.012)

    # Embossed 3D brand text on lid
    bpy.ops.object.text_add(location=(0, -0.12, 0.04))
    txt = bpy.context.active_object
    txt.data.body = brand_tag
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.extrude = 0.003
    txt.scale = (0.038, 0.038, 0.038)
    txt.data.materials.append(m_text)
    txt.parent = lid_piv

    return {"root": root, "lid": lid_piv}


def build_padlock(name, color_hex, loc=(0, 0, 0.9)):
    """Glossy color-coded padlock with animated sliding chrome U-shackle."""
    root = bpy.data.objects.new(f"Lock_{name}", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    m_body = make_mat(f"LockBody_{name}", color_hex, roughness=0.22, metallic=0.15, coat=0.65)
    m_chrome = make_mat("LockChrome", "#E2E8F0", roughness=0.14, metallic=0.95)
    m_hole = make_mat("KeyHole", "#0F172A", roughness=0.6)

    _bevel_box(f"{name}_Body", (0.075, 0.036, 0.082), (0, 0, 0), m_body, root, 0.012)
    _bevel_box(f"{name}_Keyhole", (0.012, 0.008, 0.026), (0, -0.019, -0.005), m_hole, root, 0.003)

    shackle = bpy.data.objects.new(f"{name}_Shackle", None)
    bpy.context.scene.collection.objects.link(shackle)
    shackle.parent = root
    shackle.location = (0, 0, 0.04)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.024, minor_radius=0.006, location=(0, 0, 0.022), rotation=(math.radians(90), 0, 0))
    arc = bpy.context.active_object
    arc.name = f"{name}_Arc"
    _try(bpy.ops.object.shade_smooth)
    arc.data.materials.append(m_chrome)
    arc.parent = shackle
    return {"root": root, "shackle": shackle}


def build_key(name="BlueKey", tag_hex="#2563EB", loc=(0, 0, 0.8)):
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    m_gold = make_mat("KeyMetal", "#F59E0B", roughness=0.2, metallic=0.9)
    m_tag = make_mat(f"KeyTag_{name}", tag_hex, roughness=0.25, coat=0.5)
    _bevel_box(f"{name}_Shaft", (0.065, 0.010, 0.010), (0.03, 0, 0), m_gold, root, 0.002)
    _bevel_box(f"{name}_Bow", (0.032, 0.032, 0.010), (-0.012, 0, 0), m_tag, root, 0.006)
    return root


def build_hacker_laptop(loc=(0, 0, 0.76)):
    root = bpy.data.objects.new("HackerLaptop", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    m_chassis = make_mat("LaptopBody", "#1E293B", roughness=0.3, metallic=0.8)
    m_screen = make_mat("SecureScreen", "#10B981", roughness=0.15, emission=3.5)
    m_card = make_mat("DBankCard", "#2563EB", roughness=0.2, metallic=0.3, emission=1.2)

    _bevel_box("LaptopBase", (0.46, 0.32, 0.02), (0, 0, 0.01), m_chassis, root, 0.006)
    screen_piv = bpy.data.objects.new("LaptopScreenPiv", None)
    bpy.context.scene.collection.objects.link(screen_piv)
    screen_piv.parent = root
    screen_piv.location = (0, 0.15, 0.02)
    screen_piv.rotation_euler = (math.radians(-105), 0, 0)
    _bevel_box("LaptopLid", (0.46, 0.30, 0.015), (0, 0.15, 0), m_chassis, screen_piv, 0.005)
    _bevel_box("LaptopGlow", (0.40, 0.24, 0.006), (0, 0.15, -0.009), m_screen, screen_piv, 0.002)

    card = _bevel_box("DBankCardObj", (0.14, 0.09, 0.008), (0, 0, 0.16), m_card, root, 0.004)
    return {"root": root, "card": card}
