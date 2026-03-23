from fastapi import FastAPI, Query, status
from pydantic import BaseModel, Field
from typing import Optional

app = FastAPI()

# Home Route
@app.get("/")
def home():
    return {"message": "Welcome to City Public Library"}

# Data 
books = [
    {"id": 1, "title": "Python Basics", "author": "John Smith", "genre": "Tech", "is_available": True},
    {"id": 2, "title": "History of India", "author": "Raj Kumar", "genre": "History", "is_available": True},
    {"id": 3, "title": "Science World", "author": "APJ Abdul Kalam", "genre": "Science", "is_available": False},
    {"id": 4, "title": "The Alchemist", "author": "Paulo Coelho", "genre": "Fiction", "is_available": True},
    {"id": 5, "title": "Data Structures", "author": "Mark Allen", "genre": "Tech", "is_available": False},
    {"id": 6, "title": "Space Science", "author": "NASA", "genre": "Science", "is_available": True}
]

borrow_records = []
record_counter = 1
queue = []

# Helper Functions 
def find_book(book_id):
    for book in books:
        if book["id"] == book_id:
            return book
    return None

def calculate_due_date(borrow_days, member_type):
    if member_type == "premium":
        max_days = 60
    else:
        max_days = 30

    if borrow_days > max_days:
        borrow_days = max_days

    return f"Return by: Day {15 + borrow_days}"

def filter_books_logic(genre=None, author=None, is_available=None):
    filtered = books

    if genre is not None:
        filtered = [b for b in filtered if b["genre"].lower() == genre.lower()]

    if author is not None:
        filtered = [b for b in filtered if author.lower() in b["author"].lower()]

    if is_available is not None:
        filtered = [b for b in filtered if b["is_available"] == is_available]

    return filtered

#  Pydantic Models 
class BorrowRequest(BaseModel):
    member_name: str = Field(..., min_length=2)
    book_id: int = Field(..., gt=0)
    borrow_days: int = Field(..., gt=0, le=60)
    member_id: str = Field(..., min_length=4)
    member_type: str = "regular"

class NewBook(BaseModel):
    title: str = Field(..., min_length=2)
    author: str = Field(..., min_length=2)
    genre: str = Field(..., min_length=2)
    is_available: bool = True

# Get All Books 
@app.get("/books")
def get_books():
    total = len(books)
    available = len([b for b in books if b["is_available"]])
    return {"books": books, "total_count": total, "available_count": available}

#  Books Summary 
@app.get("/books/summary")
def books_summary():
    total = len(books)
    available = len([b for b in books if b["is_available"]])
    borrowed = total - available

    genre_count = {}
    for book in books:
        genre = book["genre"]
        genre_count[genre] = genre_count.get(genre, 0) + 1

    return {
        "total_books": total,
        "available_books": available,
        "borrowed_books": borrowed,
        "genre_breakdown": genre_count
    }

#  Filter Books 
@app.get("/books/filter")
def filter_books(genre: Optional[str] = None,
                 author: Optional[str] = None,
                 is_available: Optional[bool] = None):
    filtered = filter_books_logic(genre, author, is_available)
    return {"filtered_books": filtered, "count": len(filtered)}

# Search Books 
@app.get("/books/search")
def search_books(keyword: str):
    results = []
    for book in books:
        if keyword.lower() in book["title"].lower() or keyword.lower() in book["author"].lower():
            results.append(book)

    return {"results": results, "total_found": len(results)}

# Sort Books 
@app.get("/books/sort")
def sort_books(sort_by: str = "title", order: str = "asc"):
    valid_sort = ["title", "author", "genre"]
    if sort_by not in valid_sort:
        return {"error": "Invalid sort_by field"}

    if order not in ["asc", "desc"]:
        return {"error": "Invalid order"}

    sorted_books = sorted(books, key=lambda x: x[sort_by], reverse=(order == "desc"))
    return {"sorted_books": sorted_books}

#  Pagination 
@app.get("/books/page")
def paginate_books(page: int = 1, limit: int = 3):
    total = len(books)
    total_pages = (total + limit - 1) // limit 

    # Invalid page check
    if page < 1 or page > total_pages:
        return {"error": "Invalid page number"}

    start = (page - 1) * limit
    end = start + limit
    sliced_books = books[start:end]

    return {
        "total": total,
        "total_pages": total_pages,
        "current_page": page,
        "limit": limit,
        "books": sliced_books
    }

#  Browse
@app.get("/books/browse")
def browse_books(
    keyword: str = None,
    sort_by: str = "title",
    order: str = "asc",
    page: int = 1,
    limit: int = 3
):
    result = books

    # Filter
    if keyword:
        result = [
            book for book in result
            if keyword.lower() in book["title"].lower()
            or keyword.lower() in book["author"].lower()
        ]

    # Sort
    if sort_by not in ["title", "author", "genre"]:
        return {"error": "Invalid sort field"}

    if order not in ["asc", "desc"]:
        return {"error": "Invalid order"}

    result = sorted(result, key=lambda x: x[sort_by], reverse=(order == "desc"))

    # Pagination
    total = len(result)
    total_pages = (total + limit - 1) // limit

    if page < 1 or page > total_pages:
        return {"error": "Invalid page number"}

    start = (page - 1) * limit
    end = start + limit
    paginated_result = result[start:end]

    return {
        "keyword": keyword,
        "sort_by": sort_by,
        "order": order,
        "page": page,
        "limit": limit,
        "total_results": total,
        "results": paginated_result
    }

#  Get Book by ID (KEEP THIS AFTER ALL /books/ ROUTES) 
@app.get("/books/{book_id}")
def get_book(book_id: int):
    book = find_book(book_id)
    if book:
        return book
    return {"error": "Book not found"}


# Borrow Book 
@app.post("/borrow")
def borrow_book(request: BorrowRequest):
    global record_counter

    book = find_book(request.book_id)
    if not book:
        return {"error": "Book not found"}

    if not book["is_available"]:
        return {"error": "Book already borrowed"}

    book["is_available"] = False
    due_date = calculate_due_date(request.borrow_days, request.member_type)

    record = {
        "record_id": record_counter,
        "member_name": request.member_name,
        "book_id": request.book_id,
        "due_date": due_date
    }

    borrow_records.append(record)
    record_counter += 1

    return {"message": "Book borrowed successfully", "record": record}

#  Add New Book 

@app.post("/books", status_code=201)
def add_book(book: NewBook):
    # Check duplicate title (case-insensitive)
    for b in books:
        if b["title"].lower() == book.title.lower():
            return {"error": "Book with this title already exists"}

    # Generate new ID
    new_id = max([b["id"] for b in books]) + 1 if books else 1

    new_book = book.dict()
    new_book["id"] = new_id
    books.append(new_book)
    return new_book

# Update Book 
@app.put("/books/{book_id}")
def update_book(book_id: int, genre: Optional[str] = None, is_available: Optional[bool] = None):
    book = find_book(book_id)
    if not book:
        return {"error": "Book not found"}

    if genre is not None:
        book["genre"] = genre

    if is_available is not None:
        book["is_available"] = is_available

    return {"message": "Book updated", "book": book}

# Delete Book 
@app.delete("/books/{book_id}")
def delete_book(book_id: int):
    book = find_book(book_id)
    if not book:
        return {"error": "Book not found"}

    books.remove(book)
    return {"message": f"Book '{book['title']}' deleted successfully"}

# Queue 

queue = []

@app.post("/queue/add")
def add_to_queue(member_name: str, book_id: int):
    book = find_book(book_id)

    if not book:
        return {"error": "Book not found"}

    # If book is available, don't add to queue
    if book["is_available"]:
        return {"message": "Book is available, you can borrow it"}

    # If book is NOT available, add to queue
    queue.append({
        "member_name": member_name,
        "book_id": book_id
    })

    return {"message": "Added to waiting queue"}

@app.get("/queue")
def view_queue():
    return {"queue": queue}

# Q15 Return Book 
@app.post("/return/{book_id}")
def return_book(book_id: int):
    global record_counter

    book = find_book(book_id)
    if not book:
        return {"error": "Book not found"}

    # Mark book as available
    book["is_available"] = True

    # Check queue
    for person in queue:
        if person["book_id"] == book_id:
            # Assign book to next person
            book["is_available"] = False

            due_date = calculate_due_date(5, "regular")

            borrow_records.append({
                "record_id": record_counter,
                "member_name": person["member_name"],
                "book_id": book_id,
                "due_date": due_date
            })

            record_counter += 1
            queue.remove(person)

            return {"message": "Book returned and reassigned to next member in queue"}

    return {"message": "Book returned and now available"}

#  Borrow Records Search + Page
@app.get("/borrow-records/search")
def search_borrow_records(member_name: str):
    results = []

    for record in borrow_records:
        if member_name.lower() in record["member_name"].lower():
            results.append(record)

    if not results:
        return {"message": "No records found"}

    return {
        "total_found": len(results),
        "records": results
    }


@app.get("/borrow-records/page")
def paginate_borrow_records(page: int = 1, limit: int = 2):
    total = len(borrow_records)
    total_pages = (total + limit - 1) // limit

    if page < 1 or page > total_pages:
        return {"error": "Invalid page number"}

    start = (page - 1) * limit
    end = start + limit
    sliced_records = borrow_records[start:end]

    return {
        "total_records": total,
        "total_pages": total_pages,
        "current_page": page,
        "records": sliced_records
    }

# Borrow Records 
@app.get("/borrow-records")
def get_borrow_records():
    return {"records": borrow_records, "total_records": len(borrow_records)}
