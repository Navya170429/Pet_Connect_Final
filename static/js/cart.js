/**
 * Pet Connect Cart JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    // Card number formatting
    const cardNumberInput = document.getElementById('card_number');
    if (cardNumberInput) {
        cardNumberInput.addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            let formattedValue = '';
            
            for (let i = 0; i < value.length; i++) {
                if (i > 0 && i % 4 === 0) {
                    formattedValue += ' ';
                }
                formattedValue += value[i];
            }
            
            e.target.value = formattedValue;
        });
    }
    
    // Card expiry date formatting
    window.formatExpiry = function(input) {
        let value = input.value.replace(/\D/g, '');
        if (value.length > 2) {
            input.value = value.substring(0, 2) + '/' + value.substring(2, 4);
        } else {
            input.value = value;
        }
    };
    
    // Payment method toggle
    const paymentMethods = document.querySelectorAll('input[name="payment_method"]');
    const cardDetails = document.getElementById('card-details');
    
    if (paymentMethods.length && cardDetails) {
        paymentMethods.forEach(function(method) {
            method.addEventListener('change', function() {
                if (this.value === 'Credit Card' || this.value === 'Debit Card') {
                    cardDetails.style.display = 'block';
                } else {
                    cardDetails.style.display = 'none';
                }
            });
        });
    }
    
    // Address selection toggle
    const addressRadios = document.querySelectorAll('input[name="address_id"]');
    const newAddressForm = document.getElementById('new-address-form');
    
    if (addressRadios.length && newAddressForm) {
        addressRadios.forEach(function(radio) {
            radio.addEventListener('change', function() {
                if (this.value === 'new') {
                    newAddressForm.style.display = 'block';
                } else {
                    newAddressForm.style.display = 'none';
                }
            });
        });
    }
    
    // Form validation
    const checkoutForm = document.getElementById('checkout-form');
    if (checkoutForm) {
        checkoutForm.addEventListener('submit', function(e) {
            const selectedPaymentMethod = document.querySelector('input[name="payment_method"]:checked');
            
            if (!selectedPaymentMethod) {
                e.preventDefault();
                alert('Please select a payment method.');
                return;
            }
            
            const isCardPayment = selectedPaymentMethod.value === 'Credit Card' || selectedPaymentMethod.value === 'Debit Card';
            
            if (isCardPayment) {
                const cardNumber = document.getElementById('card_number').value.replace(/\s/g, '');
                const cardExpiry = document.getElementById('card_expiry').value;
                const cardCvv = document.getElementById('card_cvv').value;
                
                if (!/^\d{13,19}$/.test(cardNumber)) {
                    e.preventDefault();
                    alert('Please enter a valid card number (13-19 digits).');
                    return;
                }
                
                if (!/^(0[1-9]|1[0-2])\/(\d{2})$/.test(cardExpiry)) {
                    e.preventDefault();
                    alert('Please enter a valid expiration date (MM/YY).');
                    return;
                }
                
                if (!/^\d{3,4}$/.test(cardCvv)) {
                    e.preventDefault();
                    alert('Please enter a valid CVV (3-4 digits).');
                    return;
                }
            }
            
            const selectedAddress = document.querySelector('input[name="address_id"]:checked');
            
            if (!selectedAddress) {
                e.preventDefault();
                alert('Please select or enter an address.');
                return;
            }
            
            if (selectedAddress.value === 'new') {
                const street1 = document.getElementById('street1').value;
                const city = document.getElementById('city').value;
                const state = document.getElementById('state').value;
                const zip = document.getElementById('zip').value;
                
                if (!street1 || !city || !state || !zip) {
                    e.preventDefault();
                    alert('Please fill in all required address fields.');
                    return;
                }
            }
        });
    }
});