import cv2
from pyzbar.pyzbar import decode

# Open the default webcam (0)
cap = cv2.VideoCapture(0)

while True:
    success, frame = cap.read()
    if not success:
        break

    # Find and decode barcodes in the current frame
    for barcode in decode(frame):
        # Extract the barcode number as a string
        barcode_data = barcode.data.decode('utf-8')
        barcode_type = barcode.type
        
        print(f"Scanned ({barcode_type}): {barcode_data}")

        # Draw a rectangle around the barcode on the screen
        (x, y, w, h) = barcode.rect
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Display the barcode text above the box
        cv2.putText(frame, barcode_data, (x, y - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    # Show the webcam feed
    cv2.imshow('Barcode Scanner', frame)

    # Press 'q' to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
