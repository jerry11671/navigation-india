import "./App.css";
import { BrowserRouter as Router, Navigate, Route, Routes } from "react-router-dom";
import { lazy, Suspense } from "react";

// Eager load only critical components
import Login from "./components/loginReg/Login";
import ProtectedRoute from "./components/ProtectedRoute";

// Lazy load all other components for better performance
const About = lazy(() => import("./components/pages/About"));
const WhyUs = lazy(() => import("./components/pages/WhyUs"));
const Company = lazy(() => import("./components/pages/Company"));
const Mission = lazy(() => import("./components/pages/Mission"));
const Vision = lazy(() => import("./components/pages/Vision"));
const Manufacturing = lazy(() => import("./components/pages/Manufacturing"));
const Extrusion = lazy(() => import("./components/pages/Extrusion"));
const Powder = lazy(() => import("./components/pages/Powder"));
const ToolRoom = lazy(() => import("./components/pages/ToolRoome"));
const Coloring = lazy(() => import("./components/pages/Coloring"));
const Register = lazy(() => import("./components/loginReg/Register"));
const OtpVerification = lazy(() => import("./components/loginReg/OtpVerify"));
const Forgot = lazy(() => import("./components/loginReg/Forgot"));
const Reset = lazy(() => import("./components/loginReg/Reset"));
const Profile = lazy(() => import("./components/pages/Profile"));
const Product = lazy(() => import("./components/pages/Product"));
const AdminDashboard = lazy(() => import("./components/admin/AdminDashboard"));
const CustomerDetails = lazy(() => import("./components/admin/CustomerDetails"));
const ProductsDetails = lazy(() => import("./components/admin/ProductsDetails"));
// import FAQs from "./components/admin/FAQs";
// import FAQsAdd from "./components/admin/FAQsAdd";
// import FAQsEdit from "./components/admin/FAQsEdit";

const HomeCmsPageAdd = lazy(() => import("./components/admin/HomeCmsPageAdd"));
const AboutCmsPageEdit = lazy(() => import("./components/admin/AboutCmsPageEdit"));
const AboutCmsPageDetails = lazy(() => import("./components/admin/AboutCmsPageDetails"));
const ManufactureMain = lazy(() => import("./components/admin/Manufactureimgadd"));
const ManufacturingCmsPageAdd = lazy(() => import("./components/admin/ManufacturingCmsPageAdd"));
const PolicyCmsPageEditor = lazy(() => import("./components/admin/CMSPolicyPageEditor"));
const FAQPage = lazy(() => import("./components/admin/faqupdate"));
const Footer = lazy(() => import("./components/admin/footerdetails"));

const PlanPriceDetails = lazy(() => import("./components/admin/PlanPriceDetails"));
const PlanPriceEdit = lazy(() => import("./components/admin/PlanPriceEdit"));
const PlanPriceAdd = lazy(() => import("./components/admin/PlanPriceAdd"));

const OrderManagement = lazy(() => import("./components/admin/OrderManagement"));
const ShippingDetail = lazy(() => import("./components/admin/ShippingDetails"));

const ProductList = lazy(() => import("./components/pages/ProductList"));
const ProductDetail = lazy(() => import("./components/pages/ProductDetail"));
const ProductEdit = lazy(() => import("./components/admin/ProductEdit"));
const ProductAdd = lazy(() => import("./components/admin/ProductAdd"));
const Designing = lazy(() => import("./components/pages/Designing"));
const Cart = lazy(() => import("./components/pages/Cart"));

const Career = lazy(() => import("./components/pages/Career"));
const CareerDetails = lazy(() => import("./components/admin/CareerDetails"));
const BillingDetails = lazy(() => import("./components/admin/BillingDetails"));
const EnquireDetails = lazy(() => import("./components/admin/EnquireDetails"));
const ContactUsDetails = lazy(() => import("./components/admin/ContactUsDetails"));
const CareerEdit = lazy(() => import("./components/admin/CareerEdit"));
const BillingEdit = lazy(() => import("./components/admin/BillingEdit"));
const ContactUsEdit = lazy(() => import("./components/admin/ContactUsEdit"));
const EnquireEdit = lazy(() => import("./components/admin/EnquireEdit"));

const Catalogue = lazy(() => import("./components/pages/Catalogue"));
const Contact = lazy(() => import("./components/pages/Contact"));
const Specification = lazy(() => import("./components/pages/Specification"));
const Billing = lazy(() => import("./components/pages/Billing"));
const BillSummary = lazy(() => import("./components/pages/BillSummary"));
const Privacy = lazy(() => import("./components/pages/Privacy"));
const Terms = lazy(() => import("./components/pages/Terms"));
const Refund = lazy(() => import("./components/pages/Refund"));
const Orders = lazy(() => import("./components/pages/Orders"));
const Thanks = lazy(() => import("./components/pages/Thanks"));
const Billet = lazy(() => import("./components/pages/Billet"));
const Fabrication = lazy(() => import("./components/pages/Fabrication"));
const Anodizing = lazy(() => import("./components/pages/Anodizing"));
const TeamList = lazy(() => import("./components/admin/TeamList"));
const OurTeam = lazy(() => import("./components/pages/OurTeam"));
const DocumentMng = lazy(() => import("./components/admin/DocumentMng"));
const RidesManagement = lazy(() => import("./components/admin/RidesManagement"));
const FareManagement = lazy(() => import("./components/admin/FareManagement"));
const TileGrid = lazy(() => import("./components/command-center/TileGrid"));
const LiveNegotiationMonitor = lazy(() => import("./components/live-ops/LiveNegotiationMonitor"));
const AdminDiagnostics = lazy(() => import("./components/admin/AdminDiagnostics"));
const SystemGraph = lazy(() => import("./components/panopticon/SystemGraph"));
const CitySimulationDashboard = lazy(() => import("./components/simulation/CitySimulationDashboard"));
const WebhookManager = lazy(() => import("./components/webhooks/WebhookManager"));
const MonitoringDashboard = lazy(() => import("./components/MonitoringDashboard"));
const ErrorTrackingDashboard = lazy(() => import("./components/ErrorTrackingDashboard"));
const AutonomousDashboard = lazy(() => import("./components/AutonomousDashboard"));
const BillingTracker = lazy(() => import("./components/BillingTracker"));
const SystemVitals = lazy(() => import("./components/SystemVitals"));

// Loading fallback component
const LoadingFallback = () => (
  <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', background: '#0a0e27' }}>
    <div style={{ textAlign: 'center' }}>
      <div style={{ fontSize: '24px', color: '#00d9ff', marginBottom: '10px' }}>⚡</div>
      <div style={{ color: '#00d9ff', fontSize: '14px' }}>Loading...</div>
    </div>
  </div>
);

function App() {
  return (
    <div className="App">
      <Router>
        <Suspense fallback={<LoadingFallback />}>
          <Routes>
          {/* <Route exact path="/" element={<Landing />} /> */}
          <Route exact path="/about" element={<ProtectedRoute><About /></ProtectedRoute>} />
          <Route exact path="/why-us" element={<ProtectedRoute><WhyUs /></ProtectedRoute>} />
          <Route exact path="/company" element={<ProtectedRoute><Company /></ProtectedRoute>} />
          <Route exact path="/mission" element={<ProtectedRoute><Mission /></ProtectedRoute>} />
          <Route exact path="/vision" element={<ProtectedRoute><Vision /></ProtectedRoute>} />
          <Route exact path="/team" element={<ProtectedRoute><OurTeam /></ProtectedRoute>} />
          <Route exact path="/manufacturing" element={<ProtectedRoute><Manufacturing /></ProtectedRoute>} />
          <Route exact path="/extrusion" element={<ProtectedRoute><Extrusion /></ProtectedRoute>} />
          <Route exact path="/powder" element={<ProtectedRoute><Powder /></ProtectedRoute>} />
          <Route exact path="/toolroom" element={<ProtectedRoute><ToolRoom /></ProtectedRoute>} />
          <Route exact path="/coloring" element={<ProtectedRoute><Coloring /></ProtectedRoute>} />
          <Route exact path="/designing" element={<ProtectedRoute><Designing /></ProtectedRoute>} />
          <Route exact path="/billet" element={<ProtectedRoute><Billet /></ProtectedRoute>} />
          <Route exact path="/fabrication" element={<ProtectedRoute><Fabrication /></ProtectedRoute>} />
          <Route exact path="/anodizing" element={<ProtectedRoute><Anodizing /></ProtectedRoute>} />

          <Route exact path="/" element={<Navigate to="/command-center" replace />} />
          <Route exact path="/admin/login" element={<Login />} />
          <Route exact path="/login" element={<Navigate to="/admin/login" replace />} />
          <Route exact path="/register" element={<ProtectedRoute><Register /></ProtectedRoute>} />
          <Route exact path="/verify-otp" element={<ProtectedRoute><OtpVerification /></ProtectedRoute>} />
          <Route exact path="/forgot" element={<ProtectedRoute><Forgot /></ProtectedRoute>} />
          <Route exact path="/reset" element={<ProtectedRoute><Reset /></ProtectedRoute>} />
          <Route exact path="/profile/:userId" element={<ProtectedRoute><Profile /></ProtectedRoute>} />

          <Route exact path="/products" element={<ProtectedRoute><Product /></ProtectedRoute>} />
          <Route exact path="/product-list" element={<ProtectedRoute><ProductList /></ProtectedRoute>} />
          <Route exact path="/product-detail/:productId" element={<ProtectedRoute><ProductDetail /></ProtectedRoute>} />
          <Route exact path="/cart" element={<ProtectedRoute><Cart /></ProtectedRoute>} />
          <Route exact path="/specification" element={<ProtectedRoute><Specification /></ProtectedRoute>} />
          <Route exact path="/billing" element={<ProtectedRoute><Billing /></ProtectedRoute>} />
          <Route exact path="/bill-summary" element={<ProtectedRoute><BillSummary /></ProtectedRoute>} />


          <Route exact path="/career" element={<ProtectedRoute><Career /></ProtectedRoute>} />
          <Route exact path="/catalogue" element={<ProtectedRoute><Catalogue /></ProtectedRoute>} />
          <Route exact path="/contact" element={<ProtectedRoute><Contact /></ProtectedRoute>} />
          <Route exact path="/privacy" element={<Privacy />} />
          <Route exact path="/terms" element={<Terms />} />
          <Route exact path="/refund" element={<Refund />} />
          <Route exact path="/orders" element={<ProtectedRoute><Orders /></ProtectedRoute>} />
          <Route exact path="/thanks" element={<ProtectedRoute><Thanks /></ProtectedRoute>} />
          
          
          <Route exact path="/command-center" element={<ProtectedRoute><TileGrid /></ProtectedRoute>} />
          <Route exact path="/panopticon/system-graph" element={<ProtectedRoute><SystemGraph /></ProtectedRoute>} />

          <Route exact path="/adminDashboard" element={<ProtectedRoute><AdminDashboard /></ProtectedRoute>} />
          <Route exact path="/customerDetails" element={<ProtectedRoute><CustomerDetails /></ProtectedRoute>} />
          <Route exact path="/productsDetails" element={<ProtectedRoute><ProductsDetails /></ProtectedRoute>} />
          <Route exact path="/productEdit/:productId" element={<ProtectedRoute><ProductEdit /></ProtectedRoute>} />
          <Route exact path="/productAdd" element={<ProtectedRoute><ProductAdd /></ProtectedRoute>} />
          <Route exact path="/ordermanagement" element={<ProtectedRoute><OrderManagement /></ProtectedRoute>} />
          <Route exact path="/shippingdetails" element={<ProtectedRoute><ShippingDetail /></ProtectedRoute>} />
          {/* <Route exact path="/faqs" element={<FAQs />} />
          <Route exact path="/faqsAdd" element={<FAQsAdd />} />
          <Route exact path="/faqsEdit/:faqsId" element={<FAQsEdit />} />           */}
          <Route exact path="/planPriceDetails" element={<ProtectedRoute><PlanPriceDetails /></ProtectedRoute>} />
          <Route exact path="/planPriceAdd" element={<ProtectedRoute><PlanPriceAdd /></ProtectedRoute>} />
          <Route exact path="/planPriceEdit/:planId" element={<ProtectedRoute><PlanPriceEdit /></ProtectedRoute>} />

          <Route exact path="/homecmsAdd" element={<ProtectedRoute><HomeCmsPageAdd /></ProtectedRoute>} />
          <Route exact path="/aboutcmsadd" element={<ProtectedRoute><AboutCmsPageDetails /></ProtectedRoute>} />
          <Route exact path="/manufactureadd" element={<ProtectedRoute><ManufactureMain/></ProtectedRoute>} />
          <Route exact path="/manufacturingcmsadd" element={<ProtectedRoute><ManufacturingCmsPageAdd/></ProtectedRoute>} />
          <Route exact path="/policycmseditor" element={<ProtectedRoute><PolicyCmsPageEditor/></ProtectedRoute>} />
          <Route exact path="/faq" element={<ProtectedRoute><FAQPage/></ProtectedRoute>} />
          <Route exact path="/footeredit" element={<ProtectedRoute><Footer/></ProtectedRoute>} />
          {/* <Route exact path="/aboutcmsUpdate" element={<AboutCmsPageEdit />} /> */}
          {/* <Route exact path="/aboutcmsAdd" element={<AboutCmsPageAdd />} /> */}
          <Route exact path="/aboutcmsUpdate" element={<ProtectedRoute><AboutCmsPageEdit /></ProtectedRoute>} /> {/* main about */}

          <Route exact path="/careerDetails" element={<ProtectedRoute><CareerDetails /></ProtectedRoute>} />
          <Route exact path="/billingdetails" element={<ProtectedRoute><BillingDetails /></ProtectedRoute>} />
          <Route exact path="/enquireDetails" element={<ProtectedRoute><EnquireDetails /></ProtectedRoute>} />
          <Route exact path="/contactUsDetails" element={<ProtectedRoute><ContactUsDetails /></ProtectedRoute>} />
          <Route exact path="/careerEdit/:careerId" element={<ProtectedRoute><CareerEdit /></ProtectedRoute>} />
          <Route exact path="/billingEdit/:billingId" element={<ProtectedRoute><BillingEdit /></ProtectedRoute>} />
          <Route exact path="/contactEdit/:contactId" element={<ProtectedRoute><ContactUsEdit /></ProtectedRoute>} />
          <Route exact path="/enquireEdit/:enquireId" element={<ProtectedRoute><EnquireEdit /></ProtectedRoute>} />
          <Route exact path="/teamEdit" element={<ProtectedRoute><TeamList /></ProtectedRoute>} />
          <Route exact path="/DocumentMng" element={<ProtectedRoute><DocumentMng /></ProtectedRoute>} />
          <Route exact path="/Pricing" element={<ProtectedRoute><Navigate to="/fare-management" replace /></ProtectedRoute>} />
          <Route exact path="/fare-management" element={<ProtectedRoute><FareManagement /></ProtectedRoute>} />
          <Route exact path="/RidesManagement" element={<ProtectedRoute><RidesManagement /></ProtectedRoute>} />
          <Route exact path="/admin/diagnostics" element={<ProtectedRoute><AdminDiagnostics /></ProtectedRoute>} />
          <Route exact path="/live-negotiations" element={<ProtectedRoute><LiveNegotiationMonitor /></ProtectedRoute>} />
          <Route exact path="/city-simulation" element={<ProtectedRoute><CitySimulationDashboard /></ProtectedRoute>} />
          <Route exact path="/admin/webhooks" element={<ProtectedRoute><WebhookManager /></ProtectedRoute>} />
          <Route exact path="/admin/vitals" element={<ProtectedRoute><SystemVitals /></ProtectedRoute>} />
          <Route exact path="/admin/monitoring" element={<ProtectedRoute><MonitoringDashboard /></ProtectedRoute>} />
          <Route exact path="/admin/errors" element={<ProtectedRoute><ErrorTrackingDashboard /></ProtectedRoute>} />
          <Route exact path="/admin/autonomous" element={<ProtectedRoute><AutonomousDashboard /></ProtectedRoute>} />
          <Route exact path="/admin/billing" element={<ProtectedRoute><BillingTracker /></ProtectedRoute>} />

          </Routes>
        </Suspense>
      </Router>
    </div>
  );
}

export default App;
