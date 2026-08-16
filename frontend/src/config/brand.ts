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
    proProductId: process.env.REACT_APP_POLAR_PRO_PRODUCT_ID || '',
    proPriceId: process.env.REACT_APP_POLAR_PRO_PRICE_ID || '',
  },
  pricing: {
    pro: {
      price: 5,
      period: 'month',
    },
  },
} as const;
