from vision.vision_simulator import generate_vision_result

from vision.vision_logger import save_vision_result



import time




def generate_batch(number_of_products):


    print("====================")
    print("VISION BATCH START")
    print("====================")


    ok = 0
    ng = 0



    for i in range(number_of_products):


        data = generate_vision_result()


        save_vision_result(data)



        if data["result"] == "OK":

            ok += 1

        else:

            ng += 1



        print(
            f"{i+1}/{number_of_products}",
            data["result"],
            data["defect_type"]
        )



        # giả lập thời gian camera
        time.sleep(0.01)



    print("====================")

    print("BATCH COMPLETE")

    print(
        "TOTAL:",
        number_of_products
    )

    print(
        "OK:",
        ok
    )

    print(
        "NG:",
        ng
    )

    print("====================")





if __name__ == "__main__":


    generate_batch(100)