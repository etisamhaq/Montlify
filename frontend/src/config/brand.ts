export const BRAND = {
  name: 'Montlify',
  siteUrl: process.env.REACT_APP_SITE_URL || 'https://montlify.com',
  bookCallUrl: process.env.REACT_APP_BOOK_CALL_URL || 'https://calendly.com',
  contactEmail: process.env.REACT_APP_CONTACT_EMAIL || 'support@montlify.com',
  // Where services / solutions pricing inquiries are sent.
  servicesEmail: process.env.REACT_APP_SERVICES_EMAIL || 'montlify.tech@gmail.com',
  social: {
    linkedin: 'https://linkedin.com/company/montlify',
    instagram: 'https://www.instagram.com/montlify.tech',
    productHunt: 'https://www.producthunt.com/products/montlify?utm_source=other&utm_medium=social',
  },
  polar: {
    // Polar product IDs are public (used client-side for checkout). Hardcode a
    // default so checkout still works if the build-time env var is unset.
    proProductId: process.env.REACT_APP_POLAR_PRO_PRODUCT_ID || '7a620e51-4f87-4a0a-a28f-f4bb3de333b7',
    proPriceId: process.env.REACT_APP_POLAR_PRO_PRICE_ID || '',
  },
  pricing: {
    pro: {
      price: 12,
      period: 'month',
    },
  },
} as const;
