def hcf(a, b):
    while b!=0:
        a, b = b, a % b
    return a

def lcm(a, b):
    return a * b // hcf(a, b)

def mul(a, b=1):
    return a * b

a = int(input("a: "))
b = int(input("b: "))
print("HCF:", hcf(a, b))
print("LCM:", lcm(a, b))