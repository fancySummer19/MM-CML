from .mmcml_base import MMCMLBase


class UyMMCML(MMCMLBase):
    DATASET_NAME = "uy_MM_CML"
    DATA_FILE = "uy_MM_CML.csv"
    MC_TEMPLATE = (
        "بېرىلگەن كۆپ خىل تاللاش سوئاللىرى ئۈچۈن سوئاللارنى ئەستايىدىل تەھلىل قىلىپ، "
        "تۆۋەندىكى تاللاشلاردىن جاۋاب بېرىڭ. بىۋاسىتە جاۋاب تاللانمىلىرى. "
        "باشقا مەزمۇن تەلەپ قىلىنمايدۇ.\n{question}\n{options}"
    )
    TF_TEMPLATE = (
        "{question}\n يۇقارقى سوئال ھەق-ناھەق مەسىلىسى. "
        "سوئالىڭىزغا جاۋابنى بىۋاسىتە ئۇيغۇرچە بېرىڭ. باشقا مەزمۇن تەلەپ قىلىنمايدۇ."
    )
    OE_TEMPLATE = (
        "{question}\n سوئالىڭىزغا جاۋابنى بىۋاسىتە ئۇيغۇرچە بېرىڭ."
    )
