"""Build a three-control pilot from synthetic MIDI messages inside Blender."""

import json
import math
import sys
from bisect import bisect_right
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


FPS = 30
BINDINGS = {("control_change", 0, 40): "fader", ("control_change", 0, 41): "eq",
            ("note_on", 0, 42): "cue", ("note_off", 0, 42): "cue"}


def decode(event):
    kind = event["type"]
    number = event["control"] if kind == "control_change" else event["note"]
    control = BINDINGS.get((kind, event["channel"], number))
    if control is None:
        return None
    value = event["value"] / 127 if kind == "control_change" else float(
        kind == "note_on" and event["velocity"] > 0
    )
    return control, value


def material(name, color, metallic=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.39
    return mat


def finish(name, mat, bevel=0):
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Rounded edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        mod = obj.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return obj


def box(name, at, size, mat, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    bpy.context.object.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(name, mat, bevel)


def cylinder(name, at, radius, depth, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=radius, depth=depth, location=at)
    return finish(name, mat, min(0.012, depth * 0.2))


def label(value, at, size, mat):
    bpy.ops.object.text_add(location=at)
    obj = bpy.context.object
    obj.name = value
    obj.data.body = value
    obj.data.size = size
    obj.data.materials.append(mat)


def parent_local(child, parent, position):
    child.parent = parent
    child.location = position


def arm(side, sleeve, skin):
    palm = box(f"{side} palm", (0, 0, 0), (0.18, 0.21, 0.07), skin, 0.034)
    for i, x in enumerate((-0.063, -0.02, 0.023, 0.066)):
        finger = box(f"{side} finger {i}", (0, 0, 0), (0.033, 0.15, 0.038), skin, 0.016)
        parent_local(finger, palm, (x, -0.12, -0.04))
        finger.rotation_euler.x = 0.29
    thumb = box(f"{side} thumb", (0, 0, 0), (0.046, 0.105, 0.048), skin, 0.02)
    sign = 1 if side == "Left" else -1
    parent_local(thumb, palm, (-sign * 0.102, -0.025, -0.032))
    thumb.rotation_euler.z = sign * 0.48
    upper = cylinder(f"{side} upper sleeve", (0, 0, 0), 0.125, 1, sleeve)
    lower = cylinder(f"{side} forearm", (0, 0, 0), 0.085, 1, sleeve)
    return palm, upper, lower


def animate_arm(parts, side, hand, pose, frame):
    palm, upper, lower = parts
    sign = 1 if side == "Left" else -1
    shoulder = Vector((sign * 0.55, 1.34, 1.43))
    wrist = hand + Vector((0, 0.09, 0.015))
    toward_wrist = wrist - shoulder
    distance = toward_wrist.length
    axis = toward_wrist.normalized()
    upper_length, lower_length = 1.36, 1.21
    if not abs(upper_length - lower_length) < distance < upper_length + lower_length:
        raise ValueError(f"{side} target is out of reach at frame {frame}")
    along = (distance**2 + upper_length**2 - lower_length**2) / (2 * distance)
    pole = Vector((sign * 0.90, 0.07, -0.55))
    bend = (pole - axis * pole.dot(axis)).normalized()
    elbow = shoulder + axis * along + bend * math.sqrt(upper_length**2 - along**2)
    palm.location = hand
    palm.rotation_euler.z = pose
    palm.keyframe_insert("location", frame=frame)
    palm.keyframe_insert("rotation_euler", frame=frame)
    for obj, start, end in ((upper, shoulder, elbow), (lower, elbow, wrist)):
        direction = end - start
        obj.location = (start + end) / 2
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = direction.to_track_quat("Z", "Y")
        obj.scale.z = direction.length + 0.08
        for path in ("location", "rotation_quaternion", "scale"):
            obj.keyframe_insert(path, frame=frame)


def add_performer(path, left, right, placeholders):
    """Retarget the pilot wrist paths to an optional rigged Mixamo GLB."""
    scene = bpy.context.scene
    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = set(scene.objects) - before
    rig, = (obj for obj in imported if obj.type == "ARMATURE")
    for obj in imported:
        obj.animation_data_clear()

    def bone(name):
        matching = [b for b in rig.pose.bones if b.name.replace(":", "").endswith(name)]
        if len(matching) != 1:
            raise ValueError(f"Expected a single Mixamo bone for {name}")
        return matching[0]

    def head(name):
        return rig.matrix_world @ bone(name).head

    left_shoulder, right_shoulder = head("LeftArm"), head("RightArm")
    center = (left_shoulder + right_shoulder) / 2
    shoulder_axis = left_shoulder - right_shoulder
    angle = -math.atan2(shoulder_axis.y, shoulder_axis.x)
    reach = (
        (head("LeftForeArm") - left_shoulder).length +
        (head("LeftHand") - head("LeftForeArm")).length
    )
    scale = 2.48 / reach
    transform = (Matrix.Translation((0, 1.91, 1.48)) @ Matrix.Rotation(angle, 4, "Z")
                 @ Matrix.Scale(scale, 4) @ Matrix.Translation(-center))
    for obj in imported:
        if obj.parent not in imported:
            obj.matrix_world = transform @ obj.matrix_world
    bpy.context.view_layer.update()

    def target(name, parent, offset):
        obj = bpy.data.objects.new(name, None)
        scene.collection.objects.link(obj)
        parent_local(obj, parent, offset)
        obj.empty_display_size = 0.035
        return obj

    def palm_basis(direction):
        forward = direction.normalized()
        across = forward.cross(Vector((0, 0, -1))).normalized()
        return Matrix((across, forward, across.cross(forward))).transposed()

    for side, (palm, upper, _) in (("Left", left), ("Right", right)):
        wrist = target(f"{side} rig wrist", palm, (0, 0.39, 0.125))
        pole = target(f"{side} rig elbow pole", upper, (0, 0, 0.52))
        forearm = bone(f"{side}ForeArm")
        ik = forearm.constraints.new("IK")
        ik.target = wrist
        ik.pole_target = pole
        ik.chain_count = 2
        ik.use_stretch = False
        hand = bone(f"{side}Hand")
        rest_rotation = (rig.matrix_world @ hand.bone.matrix_local).to_quaternion().to_matrix()
        reference = palm_basis(rest_rotation @ Vector((0, 1, 0)))
        downturned = palm_basis(Vector((0, -1, -0.39)))
        rotation = target(f"{side} rig palm rotation", palm, (0, 0, 0))
        rotation.rotation_euler = (downturned @ reference.transposed() @ rest_rotation).to_euler()
        aim = hand.constraints.new("COPY_ROTATION")
        aim.target = rotation
        for finger in ("Index", "Middle", "Ring", "Pinky"):
            for joint, degrees in enumerate((16, 24, 14), start=1):
                phalanx = bone(f"{side}Hand{finger}{joint}")
                rest_world = rig.matrix_world @ phalanx.bone.matrix_local
                down_local = rest_world.to_3x3().inverted() @ Vector((0, 0, -1))
                bend_axis = Vector((0, 1, 0)).cross(down_local).normalized()
                phalanx.rotation_mode = "AXIS_ANGLE"
                phalanx.rotation_axis_angle = (math.radians(degrees), *bend_axis)
    for obj in placeholders:
        obj.hide_render = True
        obj.hide_set(True)
    bpy.ops.file.pack_all()


def build(output, events_path, video, avatar):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 840
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("Booth ambient")
    scene.world.color = (0.23, 0.23, 0.25)
    body = material("Ink blue", (0.035, 0.061, 0.092), 0.25)
    panel = material("Mist blue", (0.115, 0.208, 0.264), 0.38)
    dark = material("Black rubber", (0.013, 0.02, 0.03), 0.2)
    ivory = material("Ivory", (0.82, 0.89, 0.93))
    cyan = material("Ice cyan", (0.055, 0.55, 0.71), 0.25)
    amber = material("Signal amber", (0.95, 0.38, 0.10))
    sleeve = material("Violet workwear", (0.16, 0.12, 0.29))
    skin = material("Warm skin", (0.62, 0.29, 0.16))
    box("Booth", (0, -0.37, -0.2), (5.8, 3.6, 0.31), dark, 0.13)
    before_controller = set(scene.objects)
    box("Controller case", (0, 0, 0.13), (4.38, 2.45, 0.33), body, 0.12)
    box("Mixer panel", (0, 0, 0.304), (1.66, 2.16, 0.048), panel, 0.055)
    for x in (-1.42, 1.42):
        cylinder("Jog bezel", (x, 0.22, 0.317), 0.64, 0.066, cyan)
        cylinder("Jog surface", (x, 0.22, 0.368), 0.58, 0.084, dark)
        cylinder("Jog center", (x, 0.22, 0.417), 0.18, 0.023, panel)
        for pad in range(4):
            box("Performance pad", (x - 0.43 + 0.25 * pad, -0.62, 0.325), (0.16, 0.15, 0.085), panel)
    box("Crossfader rail", (0, -0.73, 0.335), (1.14, 0.065, 0.018), dark)
    for i in range(-5, 6):
        box("Fader graduation", (i * 0.102, -0.85, 0.332), (0.012, 0.044, 0.012), ivory, 0)
    fader = box("Crossfader cap", (0, -0.73, 0.403), (0.16, 0.29, 0.13), cyan)
    knob = cylinder("EQ knob", (0.49, 0.44, 0.422), 0.153, 0.19, dark)
    pointer = box("EQ pointer", (0, 0, 0), (0.027, 0.13, 0.014), cyan, 0.004)
    parent_local(pointer, knob, (0, 0.062, 0.101))
    cue = box("Deck CUE", (-1.67, -0.96, 0.354), (0.29, 0.23, 0.13), amber)
    label("CROSSFADE", (-0.37, -1.02, 0.335), 0.095, ivory)
    label("EQ", (0.40, 0.11, 0.333), 0.13, ivory)
    label("CUE", (-1.47, -1.015, 0.299), 0.10, ivory)
    label("PPL   /   CLUB BOOTH", (-0.73, 0.83, 0.334), 0.115, ivory)
    bpy.ops.object.empty_add(type="PLAIN_AXES")
    controller = bpy.context.object
    controller.name = "Controller facing performer"
    for obj in set(scene.objects) - before_controller - {controller}:
        if obj.parent is None:
            obj.parent = controller
    controller.rotation_euler.z = math.pi
    bpy.context.view_layer.update()
    controller_to_world = controller.matrix_world.copy()
    assert (controller_to_world @ fader.location).y > (controller_to_world @ knob.location).y

    left = arm("Left", sleeve, skin)
    right = arm("Right", sleeve, skin)
    proxies = [obj for parts in (left, right) for obj in parts]
    proxies.extend(child for parts in (left, right) for child in parts[0].children)
    torso = box("Performer torso", (0, 1.54, 1.45), (1.36, 0.52, 0.99), sleeve, 0.19)
    neck = cylinder("Performer neck", (0, 1.44, 2.02), 0.14, 0.24, skin)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.32, location=(0, 1.42, 2.29))
    head = finish("Performer head", skin)
    head.scale = (0.83, 0.85, 1.07)
    for obj in (torso, neck, head):
        obj.select_set(False)

    events = {}
    with events_path.open(encoding="utf-8") as source:
        for line in source:
            event = json.loads(line)
            binding = decode(event)
            if binding:
                frame = round(event["elapsed_ns"] * FPS / 1e9) + 1
                events.setdefault(frame, []).append(binding)
    if not events:
        raise ValueError("No matching synthetic events")
    state = {"fader": 0.5, "eq": 0.5, "cue": 0}
    tracks = {control: {} for control in state}
    for event_frame, bindings in sorted(events.items()):
        for control, value in bindings:
            tracks[control][event_frame] = value
    active = {control: list(samples) for control, samples in tracks.items()}
    if any(not frames for frames in active.values()):
        raise ValueError("The pilot needs fader, EQ and cue events")

    def control_value(control, frame):
        frames = active[control]
        index = bisect_right(frames, frame)
        if index == 0:
            return state[control]
        previous = frames[index - 1]
        value = tracks[control][previous]
        if control != "cue" and index < len(frames) and frames[index] - previous <= 4:
            following = frames[index]
            fraction = (frame - previous) / (following - previous)
            return value + (tracks[control][following] - value) * fraction
        return value

    def weight(control, frame):
        return max((max(0, min(1, (frame - k + 11) / 11, (k + 18 - frame) / 13))
                    for k in active[control]), default=0)

    scene.frame_end = max(events) + 24
    for frame in range(1, scene.frame_end + 1):
        fader.location.x = (control_value("fader", frame) - 0.5) * 0.99
        knob.rotation_euler.z = (control_value("eq", frame) - 0.5) * math.radians(270)
        cue.location.z = 0.354 - 0.049 * control_value("cue", frame)
        fader.keyframe_insert("location", frame=frame)
        knob.keyframe_insert("rotation_euler", frame=frame)
        cue.keyframe_insert("location", frame=frame)
        fader_weight, eq_weight, cue_weight = (weight(k, frame) for k in state)
        left_rest = Vector((0.83, 0.48, 0.63))
        right_rest = Vector((-0.84, 0.48, 0.63))
        fader_target = controller_to_world @ fader.location + Vector((0, 0.12, 0.143))
        cue_target = controller_to_world @ cue.location + Vector((0, 0.17, 0.13))
        eq_target = controller_to_world @ knob.location + Vector((-0.04, 0.13, 0.175))
        left_target = left_rest.lerp(fader_target, fader_weight).lerp(cue_target, cue_weight)
        animate_arm(left, "Left", left_target, -0.10 * cue_weight, frame)
        animate_arm(right, "Right", right_rest.lerp(eq_target, eq_weight),
                    knob.rotation_euler.z * 0.33 * eq_weight, frame)

    bpy.ops.object.camera_add(location=(7.1, 2.65, 6.5))
    camera = bpy.context.object
    camera.rotation_euler = (Vector((0, 0.10, 0.83)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 6.7
    scene.camera = camera
    for name, position, power, color in (
        ("Key", (-3, -4, 7), 1200, (0.82, 0.9, 1)),
        ("Fill", (5, 0, 5), 950, (0.5, 0.76, 1)),
        ("Rim", (-1, 5, 4), 1150, (0.94, 0.51, 0.32)),
    ):
        bpy.ops.object.light_add(type="AREA", location=position)
        light = bpy.context.object
        light.name = name
        light.data.energy = power
        light.data.color = color
        light.data.size = 5
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()

    output.mkdir(parents=True, exist_ok=True)
    snapshots = {
        "crossfader": active["fader"][len(active["fader"]) // 2],
        "eq": active["eq"][len(active["eq"]) // 2],
        "cue": active["cue"][0],
    }
    scene.frame_set(snapshots["crossfader"])
    assert math.isclose(fader.location.x, (tracks["fader"][snapshots["crossfader"]] - 0.5) * 0.99, abs_tol=1e-5)
    scene.frame_set(snapshots["eq"])
    assert math.isclose(knob.rotation_euler.z, (tracks["eq"][snapshots["eq"]] - 0.5) * math.radians(270), abs_tol=1e-5)
    scene.frame_set(snapshots["cue"])
    assert math.isclose(cue.location.z, 0.305, abs_tol=1e-5)
    scene.frame_set(scene.frame_end)
    assert math.isclose(cue.location.z, 0.354, abs_tol=1e-5)
    if avatar:
        add_performer(avatar, left, right, [*proxies, torso, neck, head])
    scene.frame_set(snapshots["crossfader"])
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "dj-pilot.blend"))
    for name, frame in snapshots.items():
        scene.frame_set(frame)
        scene.render.filepath = str(output / f"{name}.png")
        bpy.ops.render.render(write_still=True)
    if video:
        scene.render.resolution_percentage = 60
        scene.render.image_settings.media_type = "VIDEO"
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.filepath = str(output / "dj-pilot.mp4")
        bpy.ops.render.render(animation=True)
    print(f"Built {scene.frame_end} frames from {sum(map(len, events.values()))} events")


if __name__ == "__main__":
    output_dir, events_file, *flags = sys.argv[sys.argv.index("--") + 1:]
    avatar = Path(flags[flags.index("--avatar") + 1]).resolve() if "--avatar" in flags else None
    build(Path(output_dir).resolve(), Path(events_file).resolve(), "--video" in flags, avatar)
