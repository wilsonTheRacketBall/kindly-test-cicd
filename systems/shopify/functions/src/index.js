// Shopify test function
console.log('Hello from Shopify!');
console.log('Testing CircleCI pipeline...');

module.exports = {
  handler: () => {
    return { message: 'Shopify works!' };
  }
};
