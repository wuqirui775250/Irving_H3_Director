"""Delivery after the completed, stitched video has passed through RelayVSR."""
import os
import uuid
import folder_paths
from comfy_api.latest import InputImpl, io
from ..adapters.delivery import fit_video


class NGRelayDelivery(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(node_id="NGRelayDelivery", display_name="Irving RelayVSR Delivery",
                         category="Irving H3 Director/Postprocess",
                         inputs=[io.String.Input("source", force_input=True),
                                 io.Int.Input("width", default=2560, min=2, max=16384, step=2),
                                 io.Int.Input("height", default=1440, min=2, max=16384, step=2),
                                 io.Combo.Input("fit", options=["crop", "pad"], default="crop")],
                         outputs=[io.Video.Output("video")])

    @classmethod
    def execute(cls, source, width, height, fit):
        target = os.path.join(folder_paths.get_temp_directory(), "irving_delivery_" + uuid.uuid4().hex + ".mp4")
        path = fit_video(source, target, width, height, fit)
        return io.NodeOutput(InputImpl.VideoFromFile(path))


NODES = [NGRelayDelivery]
