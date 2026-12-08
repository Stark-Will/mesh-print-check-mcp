"""Blender 3.6 LTS / 4.x+ N-panel Add-on: AI Mesh Prep & 3D-Print Checker."""

bl_info = {
    "name": "AI Mesh Prep & Printability Checker",
    "author": "WillStark",
    "version": (0, 1, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar (N) > AI Mesh Prep",
    "description": "Audit non-manifold edges, loose geometry, and scale on AI-generated 3D meshes and prep them for 3D printing or game engines.",
    "category": "Mesh",
}

import bmesh
import bpy


class AIMESHPREP_OT_audit(bpy.types.Operator):
    bl_idname = "aimeshprep.audit"
    bl_label = "Audit Active Mesh"
    bl_description = "Count non-manifold edges, open boundaries, loose vertices, and bounding-box dimensions"

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != "MESH":
            self.report({"WARNING"}, "Select a mesh object first.")
            return {"CANCELLED"}

        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.edges.ensure_lookup_table()
        bm.verts.ensure_lookup_table()

        boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        non_manifold = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        loose_verts = sum(1 for v in bm.verts if len(v.link_edges) == 0)
        tris = sum(max(0, len(f.verts) - 2) for f in bm.faces)
        dims = obj.dimensions
        bm.free()

        scene = context.scene
        scene.aimeshprep_summary = (
            f"Tris: {tris:,} | Open edges: {boundary} | Non-manifold: {non_manifold} | "
            f"Loose verts: {loose_verts} | Dims: {dims.x:.3f} x {dims.y:.3f} x {dims.z:.3f}"
        )
        self.report({"INFO"}, scene.aimeshprep_summary)
        return {"FINISHED"}


class AIMESHPREP_OT_quick_clean(bpy.types.Operator):
    bl_idname = "aimeshprep.quick_clean"
    bl_label = "Quick Clean (Merge + Normals)"
    bl_description = "Merge duplicate vertices, remove loose geometry, and recalculate outside normals"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        obj = context.active_object
        if not obj or obj.type != "MESH":
            self.report({"WARNING"}, "Select a mesh object first.")
            return {"CANCELLED"}

        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.remove_doubles(threshold=0.0001)
        bpy.ops.mesh.delete_loose()
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.aimeshprep.audit()
        return {"FINISHED"}


class AIMESHPREP_PT_panel(bpy.types.Panel):
    bl_label = "AI Mesh Prep"
    bl_idname = "AIMESHPREP_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AI Mesh Prep"

    def draw(self, context):
        layout = self.layout
        layout.operator("aimeshprep.audit", icon="CHECKMARK")
        layout.operator("aimeshprep.quick_clean", icon="BRUSH_DATA")
        summary = getattr(context.scene, "aimeshprep_summary", "")
        if summary:
            box = layout.box()
            for part in summary.split(" | "):
                box.label(text=part)


CLASSES = (AIMESHPREP_OT_audit, AIMESHPREP_OT_quick_clean, AIMESHPREP_PT_panel)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.aimeshprep_summary = bpy.props.StringProperty(name="Audit Summary", default="")


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    if hasattr(bpy.types.Scene, "aimeshprep_summary"):
        del bpy.types.Scene.aimeshprep_summary


if __name__ == "__main__":
    register()
