from vision.vision_config import (
    CAMERA_ID,
    MODEL_VERSION,
    DEFAULT_INSPECTION_TIME
)


from core.product_manager import product_manager



import random




def generate_vision_result(product_id=None):

    if product_id is None:
        product_id = product_manager.generate_product_id()
    if not isinstance(product_id, str) or not product_id.strip() or len(product_id) > 50:
        raise ValueError("product_id must contain 1 to 50 characters")


    defects = [

        "Missing tablet",

        "Crack blister",

        "Wrong position"

    ]


    result = random.choice(
        [
            "OK",
            "OK",
            "OK",
            "NG"
        ]
    )


    if result == "OK":

        defect_type = "None"

        confidence = round(
            random.uniform(
                0.95,
                0.99
            ),
            2
        )


    else:

        defect_type = random.choice(defects)

        confidence = round(
            random.uniform(
                0.85,
                0.98
            ),
            2
        )



    data = {

"product_id": product_id,

"result": result,

"defect_type": defect_type,

"confidence": confidence,

"camera_id": CAMERA_ID,

"inspection_time": DEFAULT_INSPECTION_TIME,

"image_path": "D:/VisionData/sample.jpg",

"model_version": MODEL_VERSION

}


    return data





if __name__ == "__main__":


    vision_data = generate_vision_result()


    print("===================")

    print("VISION DATA")

    print(vision_data)


    print("===================")


    # Preview only. Use vision_batch_generator explicitly to write simulation data.
