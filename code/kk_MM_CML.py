from .mmcml_base import MMCMLBase


class KkMMCML(MMCMLBase):
    DATASET_NAME = "kk_MM_CML"
    DATA_FILE = "kk_MM_CML.csv"
    MC_TEMPLATE = (
        "تاڭداۋ سۇراۋلارىنا تالداۋ جاساپ ، جاۋاپ بەرۋ كەرەك. "
        "تالعامعا تىكەلەي جاۋاپ بەرۋ كەرەك. \n{question}\n{options}"
    )
    TF_TEMPLATE = (
        "{question}\n جوعارىداعى ماسەلە دۇرىس پەن بۇرىس ماسەلەسى. "
        "سۇراۋعا تىكەلەي قازاق تىلىندە جاۋاپ بەرۋ كەرەك. "
        "باسقا مازمۇنداردىڭ قاجەتى جوق."
    )
    OE_TEMPLATE = (
        "{question}\n سۇراۋعا تىكەلەي قازاق تىلىندە جاۋاپ بەرۋ كەرەك."
    )
