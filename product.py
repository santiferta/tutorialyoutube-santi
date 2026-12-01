class Product:
    def __init__(self, name, price, quantity, category, description, image):
        self.name = name
        self.price = price
        self.quantity = quantity
        self.category = category
        self.description = description
        self.image = image

    def toDBCollection(self):
        return {
            'name': self.name,
            'price': self.price,
            'quantity': self.quantity,
            'category': self.category,
            'description': self.description,
            'image': self.image
        }