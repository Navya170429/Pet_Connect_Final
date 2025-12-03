# routes/main.py
from flask import Blueprint, render_template, request
from routes import fetch_all

main = Blueprint('main', __name__)

@main.route('/')
def index():
    # Fetch featured pets (4 random pets)
    pet_query = """
    SELECT p.*, b.BreedName
    FROM PET p
    JOIN BREED b ON p.BreedID = b.BreedID
    ORDER BY RAND()
    LIMIT 4
    """
    featured_pets = fetch_all(pet_query)
    
    # Add image placeholder
    for pet in featured_pets:
        id = str(pet['BreedID'])
        pet['image'] = f'{id}.png'
    
    # Fetch featured products (4 random products)
    product_query = """
    SELECT p.*, c.CategoryName
    FROM PRODUCT p
    JOIN CATEGORY c ON p.CategoryID = c.CategoryID
    ORDER BY RAND()
    LIMIT 4
    """
    featured_products = fetch_all(product_query)
    
    # Add image placeholder
    for product in featured_products:
        id = str(product['ProductID'])
        product['image'] = f'{id}.png'
    
    return render_template('index.html', 
                           featured_pets=featured_pets,
                           featured_products=featured_products)

@main.route('/search')
def search():
    # Get search query
    query = request.args.get('query', '').strip()
    
    if not query:
        # If no query provided, redirect to homepage
        return render_template('index.html')
    
    # Search pets
    pet_query = """
    SELECT p.*, b.BreedName
    FROM PET p
    JOIN BREED b ON p.BreedID = b.BreedID
    WHERE p.PetName LIKE %s OR b.BreedName LIKE %s
    ORDER BY p.PetName
    LIMIT 20
    """
    search_term = f"%{query}%"
    pets = fetch_all(pet_query, (search_term, search_term))
    
    # Search products
    product_query = """
    SELECT p.*, c.CategoryName
    FROM PRODUCT p
    JOIN CATEGORY c ON p.CategoryID = c.CategoryID
    WHERE p.ProductName LIKE %s OR p.Description LIKE %s OR c.CategoryName LIKE %s
    ORDER BY p.ProductName
    LIMIT 20
    """
    products = fetch_all(product_query, (search_term, search_term, search_term))
    
    # Add image placeholders
    for pet in pets:
        pet['image'] = f"{pet['BreedID']}.png"
        
    for product in products:
        product['image'] = f"{product['ProductID']}.png"
    
    return render_template('search_results.html', 
                          query=query,
                          pets=pets,
                          products=products,
                          total_results=len(pets) + len(products))