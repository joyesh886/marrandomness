def mul(a, b=2):
    return a * b

print("Before mul definition")  # just a demo
x = int(input("a: "))
y = int(input("b: "))
print("Mul (both):", mul(x, y))
print("Mul (default b=2):", mul(x))
