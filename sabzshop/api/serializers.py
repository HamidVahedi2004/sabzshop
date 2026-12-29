from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from shop.models import Product, Productfeature
from account.models import ShopUser
from order.models import Order


class ProductFeatureSerializer(serializers.ModelSerializer):
    
    class Meta:
        model= Productfeature
        fields= ['name', 'value']



class ProductSerializer(serializers.ModelSerializer):
    
    feature= ProductFeatureSerializer(many=True, read_only=True)
    class Meta:
        model= Product
        fields= ['id', 'name', 'new_price', 'feature']
        

        
class ShopUserSerializer(serializers.ModelSerializer):
    
    class Meta:
        model= ShopUser
        fields= ['id', 'first_name', 'last_name', 'address', 'is_staff', 'is_active', 'date_join']
        
        

class  UserRegistrationSerializer(serializers.ModelSerializer):
    
    class Meta:
        model= ShopUser
        fields= ['phone', 'first_name', 'last_name', 'address', 'password']
        extra_kwargs= {'password':{'write_only':True}}
    
    
    def validate_phone(self, phone):
        if not (phone.isdigit() and len(phone) == 11 and phone.startswith('09')):
            raise serializers.ValidationError('phone must be 11 digits and start with 09')
        return phone

    def validate_password(self, password):
        validate_password(password)
        return password

    def create(self, validated_data):
        # create_user رمز را هش می‌کند
        return ShopUser.objects.create_user(**validated_data)


class OrderSerializer(serializers.ModelSerializer):
    
    class Meta:
        model= Order
        fields= '__all__'