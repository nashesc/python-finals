// Live input rules for the attendee form fields.
// Mirrors the server-side checks in app.py so invalid characters can't be typed:
//   data-digits="N" -> digits only, max N characters (IDNO, AGE)
//   data-phone      -> digits only, max 15, optional single leading + (CONTACT NO.)
//   data-age        -> numeric range 10..100 enforced through native validity
(function () {
   const PHONE_DIGITS = 15;
   const AGE_MIN = 10;
   const AGE_MAX = 100;

   function digitsOnly(text, max) {
      const clean = text.replace(/[^0-9]/g, '');
      return max > 0 ? clean.slice(0, max) : clean;
   }

   function phoneOnly(text) {
      const hasPlus = text.trim().charAt(0) === '+';
      const clean = digitsOnly(text, PHONE_DIGITS);
      return (hasPlus ? '+' : '') + clean;
   }

   function hasAttr(field, name) {
      return field.hasAttribute(name);
   }

   function sanitize(field) {
      const raw = field.value;
      let clean = raw;
      if (field.hasAttribute('data-phone')) {
         clean = phoneOnly(raw);
      } else if (field.hasAttribute('data-digits')) {
         clean = digitsOnly(raw, parseInt(field.getAttribute('data-digits'), 10));
      }
      if (clean !== raw) field.value = clean;
   }

   function checkAge(field) {
      const value = field.value;
      field.setCustomValidity('');
      if (value === '') return;
      const age = Number(value);
      if (!/^[0-9]{1,3}$/.test(value) || age < AGE_MIN || age > AGE_MAX) {
         field.setCustomValidity('Age must be a whole number from ' + AGE_MIN + ' to ' + AGE_MAX);
      }
   }

   function handle(event) {
      const field = event.target;
      if (!field || field.tagName !== 'INPUT') return;
      if (field.hasAttribute('data-phone') || field.hasAttribute('data-digits')) sanitize(field);
      if (field.hasAttribute('data-age')) checkAge(field);
   }

   function clearRules(event) {
      const form = event.target;
      if (!form || !form.elements) return;
      Array.prototype.forEach.call(form.elements, function (field) {
         if (field.hasAttribute && field.hasAttribute('data-age')) field.setCustomValidity('');
      });
   }

   document.addEventListener('input', handle);
   document.addEventListener('change', handle);
   document.addEventListener('reset', clearRules, true);
})();
