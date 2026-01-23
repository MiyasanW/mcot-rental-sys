from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import (
    UserAttributeSimilarityValidator,
    MinimumLengthValidator,
    CommonPasswordValidator,
    NumericPasswordValidator,
)

class ThaiUserAttributeSimilarityValidator(UserAttributeSimilarityValidator):
    def validate(self, password, user=None):
        try:
            super().validate(password, user)
        except ValidationError as e:
            raise ValidationError(
                "รหัสผ่านมีความคล้ายคลึงกับข้อมูลส่วนตัวของคุณมากเกินไป",
                code='password_too_similar',
            )

class ThaiMinimumLengthValidator(MinimumLengthValidator):
    def validate(self, password, user=None):
        try:
            super().validate(password, user)
        except ValidationError as e:
            raise ValidationError(
                f"รหัสผ่านสั้นเกินไป ต้องมีความยาวอย่างน้อย {self.min_length} ตัวอักษร",
                code='password_too_short',
                params={'min_length': self.min_length},
            )

class ThaiCommonPasswordValidator(CommonPasswordValidator):
    def validate(self, password, user=None):
        try:
            super().validate(password, user)
        except ValidationError as e:
            raise ValidationError(
                "รหัสผ่านนี้สามารถคาดเดาได้ง่ายเกินไป กรุณาใช้รหัสผ่านที่ซับซ้อนกว่านี้",
                code='password_too_common',
            )

class ThaiNumericPasswordValidator(NumericPasswordValidator):
    def validate(self, password, user=None):
        try:
            super().validate(password, user)
        except ValidationError as e:
            raise ValidationError(
                "รหัสผ่านต้องไม่ประกอบด้วยตัวเลขเพียงอย่างเดียว",
                code='password_entirely_numeric',
            )
